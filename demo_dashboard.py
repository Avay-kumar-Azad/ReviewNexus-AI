"""A single Streamlit page using only generated, fictional observations."""

import streamlit as st

from synthetic_demo import CATEGORIES, ISSUES, STORES, analyze, breakdown

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
VIOLET = "#8063E6"
TEAL = "#14867D"


def reset():
    st.session_state.store = "All"
    st.session_state.category = "All"


def bars(labels, values, color, unit):
    st.echarts_chart(
        {
            "tooltip": {"trigger": "axis"},
            "grid": {"top": 8, "bottom": 30, "left": 90, "right": 38},
            "xAxis": {"type": "value", "minInterval": 1},
            "yAxis": {"type": "category", "data": labels, "inverse": True},
            "series": [{
                "name": unit, "type": "bar", "data": values, "color": color,
                "barMaxWidth": 24, "label": {"show": True, "position": "right"},
                "itemStyle": {"borderRadius": [0, 5, 5, 0]},
            }],
        },
        height=218,
        alt=unit + " by group. " + ", ".join(
            f"{label} {count}" for label, count in zip(labels, values)
        ),
    )


def dashboard():
    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown(":violet[**ReviewNexus AI**]")
        st.badge("Synthetic data", color="violet", icon=":material/science:")
    st.title("Marketplace performance")
    st.write("Compare six months of fictional ratings and complaints. No real customer records are used.")
    with st.container(horizontal=True, vertical_alignment="bottom"):
        store = st.selectbox("Marketplace", ["All", *STORES], key="store")
        category = st.selectbox("Category", ["All", *CATEGORIES], key="category")
        st.button("Reset filters", on_click=reset, icon=":material/refresh:")

    frame = analyze(store, category)
    total = int(frame.reviews.sum())
    flagged = int(frame.flagged.sum())
    monthly = breakdown(frame, "month")
    rates = monthly["Satisfied (%)"].tolist()
    issues = frame.groupby("issue").reviews.sum().reindex(ISSUES, fill_value=0)
    ratings = frame.groupby("rating").reviews.sum().reindex(range(5, 0, -1), fill_value=0)

    with st.container(horizontal=True):
        st.metric("Reviews", f"{total:,}", border=True)
        st.metric("Mean rating", f"{frame.stars.sum() / total:.2f} / 5", border=True)
        st.metric("Satisfied", f"{100 * frame.satisfied.sum() / total:.1f}%", border=True)
        st.metric("Issue flags", flagged, border=True)

    trend, complaints = st.columns([3, 2])
    with trend.container(border=True):
        st.subheader("Monthly satisfaction")
        st.caption("Share of ratings with four or five stars")
        st.echarts_chart(
            {
                "tooltip": {"trigger": "axis"},
                "grid": {"top": 12, "bottom": 30, "left": 48, "right": 22},
                "xAxis": {"type": "category", "data": MONTHS, "axisLabel": {"interval": 0}},
                "yAxis": {"type": "value", "min": 0, "max": 100,
                          "axisLabel": {"formatter": "{value}%"}},
                "series": [{
                    "name": "Satisfied (%)", "type": "line", "data": rates,
                    "color": VIOLET, "symbolSize": 9, "areaStyle": {"opacity": 0.12},
                }],
            },
            height=218,
            alt="Monthly satisfaction. " + ", ".join(
                f"{month} {rate}%" for month, rate in zip(MONTHS, rates)
            ),
        )
    with complaints.container(border=True):
        st.subheader("Complaint breakdown")
        st.caption(f"{flagged / total:.1%} of reviews have one issue flag")
        bars(list(ISSUES), issues.tolist(), TEAL, "Flags")

    detail, distribution = st.columns([3, 2])
    field = "store" if store == "All" else "category"
    with detail.container(border=True):
        st.subheader("Marketplace comparison" if field == "store" else "Category comparison")
        st.caption("Figures reflect the current filters")
        table = breakdown(frame, field).rename(columns={
            "store": "Marketplace", "category": "Category", "Average rating": "Rating",
        })
        st.dataframe(table, hide_index=True, width="stretch")
        st.caption(f"{int(frame.satisfied.sum()):,} of {total:,} reviews meet the satisfaction threshold.")
    with distribution.container(border=True):
        st.subheader("Rating distribution")
        st.caption("Review count by star rating")
        bars(["5 stars", "4 stars", "3 stars", "2 stars", "1 star"], ratings.tolist(), VIOLET, "Reviews")

    with st.expander("Monthly figures and methodology"):
        st.write("Each filter recomputes the totals in an in-memory SQLite database. "
                 "The same rules generate every sample, including at most one issue per review. "
                 "The flags are illustrative and are not model predictions.")
        st.dataframe(monthly.assign(month=MONTHS).rename(columns={"month": "Month"}),
                     hide_index=True, width="stretch")
    with st.expander("About the original research project"):
        st.write("The original project studied Amazon and Flipkart reviews using Python ETL, "
                 "PostgreSQL analytics, sentiment classification, complaint rules and Power BI. "
                 "Optional Gemini summaries used approved aggregate evidence. "
                 "This demonstration uses invented marketplaces and runs without PostgreSQL, "
                 "trained models, live AI, uploads or accounts.")


dashboard()
