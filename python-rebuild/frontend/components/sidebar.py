import streamlit as st

ROUTE_COLORS = {
    'beltline-eastside': '#00ff88',
    'candler-freedom':   '#00d4ff',
    'grant-park-loop':   '#ffb700',
    'proctor-creek':     '#00ff88',
    'path400':           '#00d4ff',
}


def render_explore_sidebar(routes: list) -> tuple:
    """Returns (selected_route dict | None, layer_dict)."""

    st.markdown('<p class="section-label">LAYERS</p>', unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        show_beltline   = st.checkbox("▬ BeltLine",      value=True, key="layer_beltline")
        show_bike_lanes = st.checkbox("▬ Bike Lanes",    value=True, key="layer_bike_lanes")
    with col2:
        show_pathway    = st.checkbox("╌ Pathways",      value=True, key="layer_pathway")
        show_backroads  = st.checkbox("╌ Backroads",     value=True, key="layer_backroads")

    st.markdown("""
    <div style="font-size:.62rem;color:#8aab98;padding:2px 0 6px 4px;display:flex;gap:10px;flex-wrap:wrap">
      <span style="color:#00ff88">▬ BeltLine</span>
      <span style="color:#00ff88">╌ Pathways</span>
      <span style="color:#ffb700">▬ Bike Lanes</span>
      <span style="color:#ffb700">╌ Backroads</span>
    </div>
    """, unsafe_allow_html=True)

    layers = dict(
        beltline=show_beltline, pathway=show_pathway,
        bike_lanes=show_bike_lanes, backroads=show_backroads,
    )
    st.markdown("---")

    st.markdown('<p class="section-label">CURATED ROUTES</p>', unsafe_allow_html=True)
    selected = st.session_state.get("selected_route")

    for route in routes:
        rid      = route.get("route_id", "")
        color    = ROUTE_COLORS.get(rid, "#00ff88")
        is_active = selected and selected.get("route_id") == rid

        st.markdown(f"""
        <div class="route-card {'route-card-active' if is_active else ''}"
             style="border-left-color:{color}">
          <div class="route-card-header">
            <span class="route-name">{route.get('name','')}</span>
            <span class="fun-score" style="color:{color};border-color:{color}44">
              {route.get('fun_score','')}
            </span>
          </div>
          <p class="route-desc">{route.get('description','')[:110]}…</p>
          <div class="route-stats">
            <span>📏 {route.get('distance_mi','')} mi</span>
            <span>⏱ {route.get('estimated_time_min','')} min</span>
            <span>⛰ {route.get('elevation_gain_ft','')} ft</span>
          </div>
          <div class="route-vibe">
            {''.join(f'<span class="vibe-tag">{v}</span>' for v in (route.get('vibe_tags') or []))}
          </div>
        </div>
        """, unsafe_allow_html=True)

        if st.button("SELECT →", key=f"sel_{rid}", use_container_width=True):
            st.session_state["selected_route"] = route
            st.rerun()

        if is_active and st.button("✕ CLEAR", key=f"clr_{rid}", use_container_width=True):
            st.session_state["selected_route"] = None
            st.rerun()

    return selected, layers
