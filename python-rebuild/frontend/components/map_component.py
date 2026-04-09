"""
Persistent Leaflet map embedded as a Streamlit HTML component.
Map only rebuilds when data hash changes — sidebar interactions do not trigger a rebuild.
"""
import json
import hashlib
import streamlit as st
import streamlit.components.v1 as components

ATLANTA_CENTER = [33.749, -84.388]
ATLANTA_ZOOM   = 12

CATEGORY_CONFIG = {
    "bike_lane":     {"label": "Bike Lane",    "icon": "🚲", "color": "#00ff88"},
    "pothole":       {"label": "Pothole",       "icon": "⚠",  "color": "#ff6b6b"},
    "pedestrian":    {"label": "Pedestrian",    "icon": "🚶", "color": "#00d4ff"},
    "signage":       {"label": "Signage",       "icon": "🪧", "color": "#ffb700"},
    "visibility":    {"label": "Visibility",    "icon": "💡", "color": "#c084fc"},
    "traffic_light": {"label": "Traffic Light", "icon": "🚦", "color": "#fb923c"},
    "other":         {"label": "Other",         "icon": "📍", "color": "#8aab98"},
}


def _data_hash(*args) -> str:
    payload = json.dumps(args, sort_keys=True, default=str)
    return hashlib.md5(payload.encode()).hexdigest()[:10]


def render_map(
    issues: list = None,
    active_route: dict = None,
    bike_lanes: dict = None,
    backroads: dict = None,
    show_beltline: bool = True,
    show_pathway: bool = True,
    show_bike_lanes: bool = True,
    show_backroads: bool = True,
    show_issues: bool = False,
    height: int = 680,
):
    """
    Render a persistent Leaflet map via st.components.v1.html().
    Only rebuilds when actual data changes, not on sidebar interactions.
    """
    issues    = issues    or []
    bike_lanes = bike_lanes or {"type": "FeatureCollection", "features": []}
    backroads  = backroads  or {"type": "FeatureCollection", "features": []}

    if active_route and "coordinates" in active_route:
        active_route = {
            "geometry":   {"type": "LineString", "coordinates": active_route["coordinates"]},
            "properties": active_route,
        }

    key = _data_hash(
        show_beltline, show_pathway, show_bike_lanes, show_backroads, show_issues,
        len(bike_lanes.get("features", [])),
        len(backroads.get("features", [])),
        len(issues),
        active_route,
    )

    issues_json       = json.dumps(issues)
    cat_json          = json.dumps(CATEGORY_CONFIG)
    active_route_json = json.dumps(active_route) if active_route else "null"
    bike_lanes_json   = json.dumps(bike_lanes)
    backroads_json    = json.dumps(backroads)

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  html,body,#map {{ width:100%; height:{height}px; background:#080e0b; }}
  .leaflet-bar a {{ background:#0d1710 !important; color:#00ff88 !important; border-color:#1a2e20 !important; }}
  .leaflet-bar a:hover {{ background:#111e14 !important; }}
  .leaflet-control-attribution {{ background:rgba(8,14,11,0.85) !important; color:#5a7a68 !important; font-size:9px; }}
  .leaflet-control-attribution a {{ color:#5a7a68 !important; }}
  .leaflet-popup-content-wrapper {{
    background:#0d1a12 !important; border:1px solid #1a2e20 !important;
    border-radius:8px !important; color:#e8f5f0 !important;
    box-shadow:0 4px 24px rgba(0,0,0,.6),0 0 20px rgba(0,255,136,.06) !important;
    font-family:'Space Grotesk',system-ui,sans-serif;
  }}
  .leaflet-popup-tip {{ background:#0d1a12 !important; }}
  .leaflet-popup-close-button {{ color:#5a7a68 !important; font-size:16px !important; }}
  .leaflet-popup-close-button:hover {{ color:#00ff88 !important; }}
  .velo-tooltip {{
    background:#0d1a12 !important; border:1px solid #1a3a22 !important;
    color:#8aab98 !important; font-family:'Space Grotesk',system-ui,sans-serif;
    font-size:11px; padding:2px 7px; border-radius:4px;
    box-shadow: 0 2px 8px rgba(0,0,0,.5);
  }}
</style>
</head>
<body>
<div id="map"></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const ISSUES        = {issues_json};
const CAT_CFG       = {cat_json};
const ACTIVE_ROUTE  = {active_route_json};
const BIKE_LANES    = {bike_lanes_json};
const BACKROADS     = {backroads_json};
const SHOW_BELTLINE   = {'true' if show_beltline   else 'false'};
const SHOW_PATHWAY    = {'true' if show_pathway    else 'false'};
const SHOW_BIKE_LANES = {'true' if show_bike_lanes else 'false'};
const SHOW_BACKROADS  = {'true' if show_backroads  else 'false'};
const SHOW_ISSUES     = {'true' if show_issues     else 'false'};

// ── Map init ──────────────────────────────────────────────────────────────
console.warn('[VELO] Map init');
const map = L.map('map', {{
  center: [{ATLANTA_CENTER[0]}, {ATLANTA_CENTER[1]}],
  zoom: {ATLANTA_ZOOM},
  zoomControl: true,
  preferCanvas: true,
}});

L.tileLayer('https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}.png', {{
  attribution: '© OpenStreetMap © CARTO',
  subdomains: 'abcd',
  maxZoom: 19,
}}).addTo(map);

// ── Strava heatmap (proxied through Django) ───────────────────────────────
L.tileLayer('http://localhost:8000/api/strava-tiles/{{z}}/{{x}}/{{y}}/', {{
  maxZoom: 15, opacity: 0.35, attribution: '© Strava',
}}).on('tileerror', () => console.warn('[VELO] Strava tile unavailable')).addTo(map);

// ── ARC bike infrastructure (4 types) ────────────────────────────────────
const arcTotal = BIKE_LANES.features ? BIKE_LANES.features.length : 0;
console.warn('[VELO] ARC features:', arcTotal, 'total');
if (arcTotal) {{
  const byType = {{ beltline:[], pathway:[], bike_lane:[] }};
  BIKE_LANES.features.forEach(f => {{
    const t = f.properties?.laneType || 'bike_lane';
    (byType[t] || byType.bike_lane).push(f);
  }});
  console.warn('[VELO] ARC split — beltline:', byType.beltline.length,
    'pathway:', byType.pathway.length, 'bike_lane:', byType.bike_lane.length);

  // [type, show_flag, color, weight, dash]
  const typeConfig = [
    {{ key:'beltline',  show:SHOW_BELTLINE,   color:'#00ff88', weight:3.5, dash:null }},
    {{ key:'pathway',   show:SHOW_PATHWAY,    color:'#00ff88', weight:2.5, dash:'8 5' }},
    {{ key:'bike_lane', show:SHOW_BIKE_LANES, color:'#ffb700', weight:2.5, dash:null }},
  ];

  typeConfig.forEach(({{ key, show, color, weight, dash }}) => {{
    if (!show || !byType[key] || !byType[key].length) return;
    const fc = {{ type:'FeatureCollection', features:byType[key] }};
    // glow pass
    L.geoJSON(fc, {{ style:{{ color, weight:weight*4, opacity:0.15 }} }}).addTo(map);
    // sharp line pass
    L.geoJSON(fc, {{
      style: {{ color, weight, opacity:0.95, dashArray:dash, lineCap:'round', lineJoin:'round' }},
      onEachFeature: (f, layer) => {{
        if (f.properties?.name) layer.bindTooltip(f.properties.name, {{sticky:true, className:'velo-tooltip'}});
      }}
    }}).addTo(map);
    console.warn('[VELO] Rendered', key, '×', byType[key].length);
  }});
}}

// ── Quiet backroads (Overpass) ─────────────────────────────────────────────
console.warn('[VELO] Backroads:', BACKROADS.features ? BACKROADS.features.length : 0, 'segments');
if (SHOW_BACKROADS && BACKROADS.features && BACKROADS.features.length) {{
  L.geoJSON(BACKROADS, {{ style: {{ color:'#ffb700', weight:8, opacity:0.12 }} }}).addTo(map);
  L.geoJSON(BACKROADS, {{
    style: {{ color:'#ffb700', weight:2, opacity:0.75, dashArray:'6 5', lineCap:'round', lineJoin:'round' }},
    onEachFeature: (f, layer) => {{
      if (f.properties?.name) layer.bindTooltip(f.properties.name, {{sticky:true, className:'velo-tooltip'}});
    }}
  }}).addTo(map);
  console.warn('[VELO] Backroads rendered ✓');
}}

// ── Active curated route ──────────────────────────────────────────────────
if (ACTIVE_ROUTE && ACTIVE_ROUTE.geometry) {{
  const routeGeo = {{type:'Feature', geometry:ACTIVE_ROUTE.geometry}};
  L.geoJSON(routeGeo, {{ style:{{ color:'#ffb700', weight:14, opacity:0.15 }} }}).addTo(map);
  L.geoJSON(routeGeo, {{ style:{{ color:'#ffb700', weight:4,  opacity:1, lineCap:'round' }} }}).addTo(map);
  map.fitBounds(L.geoJSON(routeGeo).getBounds(), {{padding:[60,60]}});
}}

// ── Civic issue markers ───────────────────────────────────────────────────
console.warn('[VELO] Civic issues:', ISSUES.length, 'markers');
if (SHOW_ISSUES && ISSUES.length) {{
  ISSUES.forEach(issue => {{
    const cat  = CAT_CFG[issue.category] || CAT_CFG['other'];
    const src  = issue.source === 'seeclickfix' ? '311' : issue.source === 'reddit' ? 'Reddit' : 'Community';
    const icon = L.divIcon({{
      className: '',
      html: `<div style="--c:${{cat.color}};background:#0a0e0b;border:1.5px solid ${{cat.color}};
                  border-radius:4px;width:22px;height:22px;display:flex;align-items:center;
                  justify-content:center;font-size:11px;cursor:pointer;
                  box-shadow:0 0 8px ${{cat.color}}55">${{cat.icon}}</div>`,
      iconSize:[22,22], iconAnchor:[11,11], popupAnchor:[0,-14],
    }});
    L.marker([issue.lat, issue.lng], {{icon}})
      .bindPopup(`
        <div style="min-width:200px;font-family:'Space Grotesk',system-ui,sans-serif">
          <div style="display:flex;gap:6px;align-items:center;margin-bottom:6px">
            <span style="font-size:.6rem;text-transform:uppercase;letter-spacing:1px;color:${{cat.color}};
                         font-weight:700;border:1px solid ${{cat.color}}44;padding:1px 6px;border-radius:3px">
              ${{cat.label}}</span>
            <span style="font-size:.58rem;color:#5a7a68;text-transform:uppercase">${{src}}</span>
          </div>
          <div style="font-weight:700;font-size:.9rem;color:#e8f5f0;line-height:1.3;margin-bottom:8px">
            ${{issue.title}}</div>
          <div style="display:flex;align-items:center;justify-content:space-between">
            <span style="font-family:monospace;font-size:.75rem;color:${{cat.color}}">${{issue.vote_count||0}} signatures</span>
            ${{issue.external_url ? `<a href="${{issue.external_url}}" target="_blank"
              style="font-size:.68rem;color:#5a7a68;font-weight:600;text-decoration:none">VIEW ↗</a>` : ''}}
          </div>
        </div>`, {{maxWidth:260}})
      .addTo(map);
  }});
}}

console.warn('[VELO] Map render complete ✓');
</script>
</body>
</html>"""

    if st.session_state.get("_map_key") != key:
        st.session_state["_map_html"] = html
        st.session_state["_map_key"]  = key

    components.html(st.session_state["_map_html"], height=height, scrolling=False)
