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

    st.markdown("""
    <div style="font-size:.62rem;color:#8aab98;padding:2px 0 8px 4px;display:flex;gap:10px;flex-wrap:wrap">
      <span style="color:#00ff88">▬ BeltLine</span>
      <span style="color:#00ff88">╌ Pathways</span>
      <span style="color:#ffb700">▬ Bike Lanes</span>
      <span style="color:#ffb700">╌ Backroads</span>
    </div>
    <p style="font-size:.6rem;color:#5a7a68;padding-bottom:6px">
      Toggle layers using the control panel on the map ↗
    </p>
    """, unsafe_allow_html=True)

    layers = dict(beltline=True, pathway=True, bike_lanes=True, backroads=True)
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
