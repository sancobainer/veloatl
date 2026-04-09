"""
VELO ATL — Streamlit frontend
Architecture:
  - Sidebar: navigation tabs, route cards, layer toggles, civic issues
  - Main: persistent Leaflet map (HTML component, never rebuilt on sidebar interaction)
  - Backend: Django REST API at localhost:8000
  - Map only rebuilds when DATA changes (route selection, layer toggle, new issues)
"""
import uuid
import streamlit as st

# ── Page config (must be first Streamlit call) ─────────────────────────────
st.set_page_config(
    page_title="VELO ATL",
    page_icon="🚲",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Imports after page config ──────────────────────────────────────────────
from lib.api_client import get_issues, get_routes, get_my_votes, get_bike_lanes, get_backroads, debug_overpass
from components.map_component import render_map
from components.sidebar import render_explore_sidebar
from components.civic_panel import render_civic_panel

# ── Load CSS ───────────────────────────────────────────────────────────────
def load_css():
    with open("styles/main.css") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

load_css()

# ── Session state init ─────────────────────────────────────────────────────
if "device_id" not in st.session_state:
    st.session_state["device_id"] = str(uuid.uuid4())

if "active_tab" not in st.session_state:
    st.session_state["active_tab"] = "explore"

if "selected_route" not in st.session_state:
    st.session_state["selected_route"] = None

if "civic_issues_loaded" not in st.session_state:
    st.session_state["civic_issues_loaded"] = False

# ── Sidebar ────────────────────────────────────────────────────────────────
with st.sidebar:
    # Header
    st.markdown("""
    <div class="sidebar-header">
      <div class="logo-mark">🚲</div>
      <div class="logo-text">
        <span class="logo-title">VELO ATL</span>
        <span class="logo-sub">Unbeaten Paths</span>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # Tab navigation
    tab_col1, tab_col2 = st.columns(2)
    with tab_col1:
        if st.button("EXPLORE", use_container_width=True,
                     type="primary" if st.session_state["active_tab"] == "explore" else "secondary"):
            st.session_state["active_tab"] = "explore"
    with tab_col2:
        if st.button("CITY ISSUES", use_container_width=True,
                     type="primary" if st.session_state["active_tab"] == "civic" else "secondary"):
            st.session_state["active_tab"] = "civic"
            st.session_state["civic_issues_loaded"] = True

    st.markdown("---")

    # ── Data debug controls (always visible in sidebar) ────────────────────
    col_r, col_d = st.columns(2)
    with col_r:
        do_refresh = st.button("↺ Refresh", key="refresh_data", use_container_width=True)
    with col_d:
        do_debug = st.button("🔍 Debug", key="debug_overpass", use_container_width=True)

    st.markdown("---")

    # ── Explore tab ────────────────────────────────────────────────────────
    if st.session_state["active_tab"] == "explore":
        routes = get_routes()
        selected_route, layers = render_explore_sidebar(routes)

    # ── City Issues tab ────────────────────────────────────────────────────
    else:
        layers = dict(beltline=True, greenways=True, backroads=False)

        with st.spinner("Loading city data…"):
            # Use cache — no refetch unless cache expires (5 min)
            civic_issues = get_issues()

        device_id = st.session_state["device_id"]
        my_votes  = get_my_votes(device_id)

        render_civic_panel(civic_issues, device_id, my_votes)

# ── Main map area ──────────────────────────────────────────────────────────
# Determine what to pass to the map.
# CRITICAL: Only the variables below affect map re-renders.
# Sidebar-only interactions (scrolling, reading cards) do NOT change these.

is_civic = st.session_state["active_tab"] == "civic"

if is_civic:
    issues_for_map = get_issues() if st.session_state.get("civic_issues_loaded") else []
    active_route   = None
else:
    issues_for_map = []
    active_route   = st.session_state.get("selected_route")

show_beltline   = st.session_state.get("layer_beltline",   True)
show_pathway    = st.session_state.get("layer_pathway",    True)
show_bike_lanes = st.session_state.get("layer_bike_lanes", True)
show_backroads  = st.session_state.get("layer_backroads",  True)

# ── Data loading ───────────────────────────────────────────────────────────
with st.spinner("Fetching bike lanes…"):
    need_arc = show_beltline or show_pathway or show_bike_lanes
    bike_lanes_data = get_bike_lanes() if need_arc else {"type": "FeatureCollection", "features": []}
n_lanes = len(bike_lanes_data.get("features", []))
print(f"[VELO] app: bike_lanes_data has {n_lanes} features", flush=True)

with st.spinner("Fetching backroads…"):
    backroads_data = get_backroads() if show_backroads else {"type": "FeatureCollection", "features": []}
n_roads = len(backroads_data.get("features", []))
print(f"[VELO] app: backroads_data has {n_roads} features", flush=True)

# Handle sidebar button actions
if do_refresh:
    get_bike_lanes.clear()
    get_backroads.clear()
    st.rerun()

if do_debug:
    ATLANTA_BBOX = "33.65,-84.55,33.89,-84.28"
    with st.spinner("Running debug queries (no cache)…"):
        lane_ql = f"""[out:json][timeout:30][bbox:{ATLANTA_BBOX}];
(way[highway=cycleway];way[cycleway=lane];way[cycleway=shared_lane];);out geom qt 10;"""
        road_ql = f"""[out:json][timeout:30][bbox:{ATLANTA_BBOX}];
(way[highway=living_street];way[highway=residential][surface=asphalt];);out geom qt 10;"""
        lane_result = debug_overpass(lane_ql, "BikeLanes-debug")
        road_result = debug_overpass(road_ql, "Backroads-debug")
    with st.expander("🔍 Debug results", expanded=True):
        st.write("**Bike Lanes raw Overpass response:**")
        st.json(lane_result)
        st.write("**Backroads raw Overpass response:**")
        st.json(road_result)

render_map(
    issues          = issues_for_map,
    active_route    = active_route,
    bike_lanes      = bike_lanes_data,
    backroads       = backroads_data,
    show_beltline   = show_beltline,
    show_pathway    = show_pathway,
    show_bike_lanes = show_bike_lanes,
    show_backroads  = show_backroads,
    show_issues     = is_civic,
    height          = 700,
)

# ── Footer attribution ─────────────────────────────────────────────────────
st.markdown("""
<div style="text-align:center;padding:8px 0;font-family:monospace;font-size:.6rem;color:#2a3f30">
  DATA: OpenStreetMap · SeeClickFix · Reddit · CartoDB · Nominatim
</div>
""", unsafe_allow_html=True)
