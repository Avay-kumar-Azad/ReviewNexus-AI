"""Standalone publication demo. Only the synthetic page is registered."""

import streamlit as st

from synthetic_demo import CATEGORIES, ISSUES, STORES, analyze, breakdown


def reset():
    st.session_state.store = "All"
    st.session_state.category = "All"


def dashboard():
    st.caption("REVIEWNEXUS AI   /   SYNTHETIC DEMONSTRATION")
    st.title("Marketplace performance")
    st.write("Explore six fictional months of ratings and service issues. All figures are generated locally.")
    with st.container(horizontal=True, vertical_alignment="bottom"):
        store = st.selectbox("Marketplace", ["All", *STORES], key="store")
        category = st.selectbox("Category", ["All", *CATEGORIES], key="category")
        st.button("Reset filters", on_click=reset, icon=":material/refresh:")

    frame = analyze(store, category)
    total = int(frame.reviews.sum())
    with st.container(horizontal=True):
        st.metric("Reviews", f"{total:,}", border=True)
        st.metric("Mean rating", f"{frame.stars.sum() / total:.2f} / 5", border=True)
        st.metric("Satisfied", f"{100 * frame.satisfied.sum() / total:.1f}%", border=True)
        st.metric("Issue flags", int(frame.flagged.sum()), border=True)

    monthly = breakdown(frame, "month")
    rates = monthly["Satisfied (%)"].tolist()
    counts = frame.groupby("issue").reviews.sum().reindex(ISSUES, fill_value=0)
    left, right = st.columns([3, 2])
    with left.container(border=True):
        st.subheader("Satisfaction by month")
        st.caption("Share of ratings with four or five stars")
        st.echarts_chart({
            "tooltip": {"trigger": "axis"},
            "grid": {"top": 14, "bottom": 32, "left": 52, "right": 24},
            "xAxis": {"type": "category", "data": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]},
            "yAxis": {"type": "value", "min": 0, "max": 100, "axisLabel": {"formatter": "{value}%"}},
            "series": [{"name": "Satisfied (%)", "type": "line", "data": rates,
                        "color": "#7053CE", "symbolSize": 9, "areaStyle": {"opacity": 0.11}}],
        }, height=245, alt=f"January to June satisfaction percentages: {rates}")
    with right.container(border=True):
        st.subheader("Reported issues")
        st.caption("At most one fictional issue per review")
        st.echarts_chart({
            "tooltip": {"trigger": "axis"},
            "grid": {"top": 14, "bottom": 32, "left": 90, "right": 34},
            "xAxis": {"type": "value", "minInterval": 1},
            "yAxis": {"type": "category", "data": list(ISSUES)},
            "series": [{"name": "Flags", "type": "bar", "data": counts.tolist(),
                        "color": "#14867D", "barMaxWidth": 32,
                        "label": {"show": True, "position": "right"}}],
        }, height=245, alt=f"Flag counts by issue: {counts.to_dict()}")
    dimension = "store" if store == "All" else "category"
    st.subheader("Marketplace comparison" if dimension == "store" else "Category detail")
    st.dataframe(breakdown(frame, dimension).rename(columns={dimension: dimension.title()}),
                 hide_index=True, width="stretch")
    with st.expander("How to read this demo"):
        st.write("Each filter recomputes the counts in an in-memory SQLite database. "
                 "Issue flags follow fixture rules and do not represent model predictions. "
                 "No reviews are uploaded and no external service is contacted.")
        st.dataframe(monthly, hide_index=True, width="stretch")


dashboard()
