"""
Thin client for the Django REST API.
All functions cache results in st.session_state to avoid re-fetching on every rerun.
"""
import time
import requests
import streamlit as st

API_BASE = "http://localhost:8000/api"
TIMEOUT  = 10


def _get(path: str, params: dict = None) -> dict | list | None:
    try:
        r = requests.get(f"{API_BASE}{path}", params=params, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.warning(f"API error [{path}]: {e}")
        return None


def _post(path: str, data: dict) -> dict | None:
    try:
        r = requests.post(f"{API_BASE}{path}", json=data, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.warning(f"API error [{path}]: {e}")
        return None


# ── Cached fetchers ────────────────────────────────────────────────────────

@st.cache_data(ttl=300, show_spinner=False)
def get_issues(category: str = "all") -> list:
    data = _get("/issues/", params={"category": category})
    return data if isinstance(data, list) else []


@st.cache_data(ttl=600, show_spinner=False)
def get_routes() -> list:
    data = _get("/routes/")
    return data if isinstance(data, list) else []


@st.cache_data(ttl=60, show_spinner=False)
def get_stats() -> dict:
    return _get("/stats/") or {}


def vote_on_issue(issue_id: int, device_id: str) -> dict:
    result = _post(f"/issues/{issue_id}/vote/", {"device_id": device_id})
    if result:
        # Invalidate issues cache so vote counts refresh
        get_issues.clear()
    return result or {}


OVERPASS_URL = "https://overpass-api.de/api/interpreter"
ATLANTA_BBOX = "33.65,-84.55,33.89,-84.28"


def debug_overpass(ql: str, label: str) -> dict:
    """Run an Overpass query with NO cache and return a full debug summary."""
    url = "https://overpass-api.de/api/interpreter"
    print(f"[VELO DEBUG] {label}: posting to {url}", flush=True)
    try:
        r = requests.post(
            url,
            data={"data": ql},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=35,
        )
        print(f"[VELO DEBUG] {label}: HTTP {r.status_code}, body length {len(r.text)}", flush=True)
        raw_preview = r.text[:300]
        print(f"[VELO DEBUG] {label}: body preview: {raw_preview}", flush=True)

        result = {
            "http_status": r.status_code,
            "body_length": len(r.text),
            "body_preview": raw_preview,
        }

        if r.status_code == 200 and r.text.strip():
            body = r.json()
            elements = body.get("elements", [])
            with_geom = sum(1 for e in elements if e.get("geometry"))
            result.update({
                "total_elements": len(elements),
                "elements_with_geometry": with_geom,
                "remark": body.get("remark", "none"),
                "sample_tags": elements[0].get("tags", {}) if elements else {},
                "sample_has_geometry": bool(elements[0].get("geometry")) if elements else False,
            })
        print(f"[VELO DEBUG] {label}: result={result}", flush=True)
        return result
    except Exception as e:
        print(f"[VELO DEBUG] {label}: exception — {e}", flush=True)
        return {"error": str(e), "url": url}

OVERPASS_MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.openstreetmap.fr/api/interpreter",
]

def _overpass(ql: str, timeout: int = 45, label: str = "query") -> list:
    """POST a query to Overpass with automatic mirror fallback on 504."""
    last_err = None
    for mirror in OVERPASS_MIRRORS:
        print(f"[VELO] {label}: trying {mirror} …", flush=True)
        try:
            r = requests.post(
                mirror,
                data={"data": ql},
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=timeout + 10,
            )
            print(f"[VELO] {label}: HTTP {r.status_code}", flush=True)
            r.raise_for_status()
            elements = r.json().get("elements", [])
            print(f"[VELO] {label}: {len(elements)} elements received from {mirror}", flush=True)
            return elements
        except Exception as e:
            print(f"[VELO] {label}: FAILED on {mirror} — {e}", flush=True)
            last_err = e
            continue
    raise last_err


def _ways_to_geojson(elements: list, props_fn) -> dict:
    """Convert Overpass way elements (with geometry) to a GeoJSON FeatureCollection."""
    features = []
    for el in elements:
        geom = el.get("geometry", [])
        if len(geom) < 2:
            continue
        features.append({
            "type": "Feature",
            "geometry": {"type": "LineString", "coordinates": [[p["lon"], p["lat"]] for p in geom]},
            "properties": props_fn(el.get("tags", {})),
        })
    return {"type": "FeatureCollection", "features": features}


ARC_BIKE_URL = (
    "https://services1.arcgis.com/Ug5xGQbHsD8zuZzM/ArcGIS/rest/services"
    "/Bike_Ped_Trails_Facilities_2025/FeatureServer/110/query"
)

@st.cache_data(ttl=86400, show_spinner=False)
def get_bike_lanes() -> dict:
    """
    Fetch Atlanta bike lanes from the Atlanta Regional Commission ArcGIS service.
    Classifies by protection level using Buffer_exists + Buffer_width fields.
    Paginates automatically to retrieve all features (max 2000 per page).
    """
    print("[VELO] get_bike_lanes: fetching from ARC ArcGIS service…", flush=True)
    all_features = []
    offset = 0
    page = 0

    while True:
        page += 1
        params = {
            "where":             "1=1",
            "outFields":         "Name,Facility_type,Buffer_exists,Buffer_width,Beltline,City_name,Width",
            "outSR":             "4326",
            "f":                 "geojson",
            "resultRecordCount": 2000,
            "resultOffset":      offset,
        }
        try:
            r = requests.get(ARC_BIKE_URL, params=params, timeout=30)
            print(f"[VELO] get_bike_lanes: page {page} HTTP {r.status_code}", flush=True)
            r.raise_for_status()
            data = r.json()
        except Exception as e:
            print(f"[VELO] get_bike_lanes: page {page} failed — {e}", flush=True)
            break

        features = data.get("features", [])
        print(f"[VELO] get_bike_lanes: page {page} got {len(features)} features", flush=True)
        all_features.extend(features)

        # Stop if no more pages
        if not data.get("exceededTransferLimit") or len(features) == 0:
            break
        offset += 2000

    def lane_type(props):
        beltline = str(props.get("Beltline", "2"))
        ftype    = str(props.get("Facility_type", "1"))
        if beltline == "1":
            return "beltline"
        if ftype in ("3", "4", "5"):
            return "pathway"
        return "bike_lane"

    features_out = []
    for f in all_features:
        geom = f.get("geometry")
        props = f.get("properties") or {}
        if not geom:
            continue
        # ArcGIS returns either LineString or MultiLineString
        features_out.append({
            "type":       "Feature",
            "geometry":   geom,
            "properties": {
                "laneType": lane_type(props),
                "name":     props.get("Name"),
                "width":    props.get("Width"),
            },
        })

    counts = {}
    for f in features_out:
        lt = f["properties"]["laneType"]
        counts[lt] = counts.get(lt, 0) + 1
    print(f"[VELO] get_bike_lanes: total {len(features_out)} features — {counts}", flush=True)
    return {"type": "FeatureCollection", "features": features_out}


@st.cache_data(ttl=86400, show_spinner=False)
def get_backroads() -> dict:
    """Quiet residential streets and paths comfortable for cycling."""
    print("[VELO] get_backroads: starting fetch…", flush=True)
    ql = f"""
    [out:json][timeout:60][bbox:{ATLANTA_BBOX}];
    (
      way[highway=living_street];
      way[highway=residential][surface~"asphalt|paved|concrete"];
      way[highway=path][bicycle!=no];
      way[highway=footway][bicycle=yes];
      way[highway=track][bicycle!=no];
    );
    out geom qt 2000;
    """
    try:
        elements = _overpass(ql, 60, label="Backroads")
    except Exception as e:
        print(f"[VELO] get_backroads: ALL mirrors failed — {e}", flush=True)
        st.warning(f"Backroads fetch failed: {e}")
        return {"type": "FeatureCollection", "features": []}

    geojson = _ways_to_geojson(elements, lambda t: {
        "highway": t.get("highway"),
        "name": t.get("name"),
        "surface": t.get("surface"),
    })
    print(f"[VELO] get_backroads: parsed {len(geojson['features'])} features", flush=True)
    return geojson


def get_my_votes(device_id: str) -> set:
    data = _get("/votes/mine/", params={"device_id": device_id})
    if data:
        return set(data.get("voted_issue_ids", []))
    return set()
