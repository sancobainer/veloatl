"""
City Issues panel — filterable list, vote button, stats.
Voting calls Django API. Uses st.session_state for optimistic UI.
"""
import streamlit as st
import altair as alt
import pandas as pd
from lib.api_client import vote_on_issue, get_stats

CATEGORIES = {
    "all":          {"label": "All",          "icon": "⬡",  "color": "#e8f5f0"},
    "bike_lane":    {"label": "Bike Lane",     "icon": "🚲", "color": "#00ff88"},
    "pothole":      {"label": "Pothole",       "icon": "⚠",  "color": "#ff6b6b"},
    "pedestrian":   {"label": "Pedestrian",    "icon": "🚶", "color": "#00d4ff"},
    "signage":      {"label": "Signage",       "icon": "🪧", "color": "#ffb700"},
    "visibility":   {"label": "Visibility",    "icon": "💡", "color": "#c084fc"},
    "traffic_light":{"label": "Traffic Light", "icon": "🚦", "color": "#fb923c"},
    "other":        {"label": "Other",         "icon": "📍", "color": "#8aab98"},
}


def render_civic_panel(issues: list, device_id: str, my_votes: set):
    """Renders the full City Issues panel in the sidebar."""

    # ── Stats bar ──────────────────────────────────────────────────────────
    total_votes = sum(i.get("vote_count", 0) for i in issues)
    c1, c2 = st.columns(2)
    c1.metric("Open Issues", len(issues))
    c2.metric("Total Signatures", total_votes)

    st.markdown("---")

    # ── Category filter ────────────────────────────────────────────────────
    st.markdown('<p class="section-label">FILTER BY TYPE</p>', unsafe_allow_html=True)

    cat_keys = list(CATEGORIES.keys())
    cat_labels = [f"{CATEGORIES[k]['icon']} {CATEGORIES[k]['label']}" for k in cat_keys]

    selected_idx = st.session_state.get("civic_cat_idx", 0)
    choice = st.radio("Category", cat_labels, index=selected_idx,
                      label_visibility="collapsed", horizontal=False)
    selected_cat = cat_keys[cat_labels.index(choice)]
    st.session_state["civic_cat_idx"] = cat_keys.index(selected_cat)

    # ── Filter + sort issues ───────────────────────────────────────────────
    filtered = issues if selected_cat == "all" else [i for i in issues if i.get("category") == selected_cat]
    sorted_issues = sorted(filtered, key=lambda x: x.get("vote_count", 0), reverse=True)

    st.markdown(f'<p class="section-label">{len(sorted_issues)} ISSUES</p>', unsafe_allow_html=True)

    # ── Mini chart ─────────────────────────────────────────────────────────
    if filtered:
        df = pd.DataFrame(filtered).assign(
            color=lambda d: d['category'].map({k: v['color'] for k,v in CATEGORIES.items()})
        ).head(10)

        chart = alt.Chart(df).mark_bar(cornerRadiusTopRight=3, cornerRadiusBottomRight=3).encode(
            y=alt.Y('title:N', sort='-x', title=None,
                    axis=alt.Axis(labelColor='#5a7a68', labelFontSize=9, labelLimit=130)),
            x=alt.X('vote_count:Q', title='Signatures',
                    axis=alt.Axis(labelColor='#5a7a68', labelFontSize=9, gridColor='#1a2e20')),
            color=alt.Color('color:N', scale=None),
            tooltip=['title', 'category', 'vote_count', 'source'],
        ).properties(
            height=min(len(df) * 28, 240),
            background='#080e0b',
        ).configure_view(strokeOpacity=0).configure_axis(domainColor='#1a2e20')

        st.altair_chart(chart, use_container_width=True)

    st.markdown("---")

    # ── Issue cards ────────────────────────────────────────────────────────
    for issue in sorted_issues[:30]:   # cap at 30 for perf
        cat = CATEGORIES.get(issue.get("category", "other"), CATEGORIES["other"])
        color = cat["color"]
        issue_id = issue["id"]
        has_voted = issue_id in my_votes or st.session_state.get(f"voted_{issue_id}", False)
        vote_count = issue.get("vote_count", 0) + (1 if st.session_state.get(f"voted_{issue_id}") else 0)

        src_badge = {"seeclickfix": "311", "reddit": "Reddit"}.get(issue.get("source",""), "Community")

        st.markdown(f"""
        <div class="issue-card">
          <div class="issue-card-top">
            <span style="font-size:1rem">{cat['icon']}</span>
            <span class="issue-card-title">{issue.get('title','')[:100]}</span>
          </div>
          <div class="issue-card-bottom">
            <span class="source-badge">{src_badge}</span>
            <span class="vote-display" style="color:{'#00ff88' if has_voted else '#5a7a68'}">
              {'✦ ' if has_voted else ''}{vote_count} votes
            </span>
          </div>
        </div>
        """, unsafe_allow_html=True)

        btn_label = "✦ SIGNED" if has_voted else f"+ SIGN  ({vote_count})"
        btn_disabled = has_voted or issue.get("source") in ("seeclickfix", "reddit")

        if not btn_disabled:
            if st.button(btn_label, key=f"vote_{issue_id}", use_container_width=True,
                         disabled=btn_disabled):
                result = vote_on_issue(issue_id, device_id)
                if not result.get("already_voted"):
                    st.session_state[f"voted_{issue_id}"] = True
                st.rerun()
        else:
            help_text = "Vote on 311/Reddit at source" if issue.get("source") in ("seeclickfix","reddit") else None
            st.button(btn_label, key=f"vote_{issue_id}", disabled=True,
                      use_container_width=True, help=help_text)
