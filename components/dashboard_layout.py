
"""
ReviewNexus AI
Reusable Common Dashboard Layout

Day 3 - Step 3.7.4
"""

import streamlit as st
import plotly.express as px

from components.dashboard_config import (
    get_dashboard_config,
    SENTIMENT_COLORS,
    PLATFORM_COLORS
)

from components.page_layout import (
    render_page_header,
    render_section_header,
    render_empty_state,
    render_page_footer
)

from components.filters import (
    render_dashboard_filters
)

from components.filter_demo_data import (
    generate_filter_demo_data
)

from components.loading import (
    dashboard_loading,
    loading_spinner
)

from components.error_handler import (
    render_error_panel
)

from components.validation_report import (
    render_validation_report
)

from services.dashboard_service import (
    load_dashboard_data,
    filter_dashboard_data
)

from services.analytics_service import (
    calculate_business_metrics,
    get_sentiment_distribution,
    get_rating_distribution,
    get_category_performance,
    get_brand_performance,
    get_monthly_trends,
    get_top_rated_products
)


# ==========================================
# CACHED DEMONSTRATION DATA
# ==========================================

@st.cache_data
def load_shared_demo_data():

    return generate_filter_demo_data(
        total_reviews=1000,
        seed=42
    )


# ==========================================
# DASHBOARD HEADER
# ==========================================

def render_dashboard_header(dashboard_key):

    config = get_dashboard_config(
        dashboard_key
    )

    render_page_header(
        title=config["title"],
        description=config["description"],
        section="Analytical Intelligence",
        icon=config["icon"],
        status="Development Preview"
    )

    st.warning(
        "Development Preview: This dashboard "
        "uses synthetic review data. "
        "These are not actual customer reviews."
    )


# ==========================================
# DATA QUALITY SECTION
# ==========================================

def render_dashboard_quality(
    report,
    page_key
):

    with st.expander(
        "Dataset Quality & Validation",
        expanded=False
    ):

        st.caption(
            "Validation report for the complete "
            "synthetic source dataset."
        )

        render_validation_report(
            report,
            page_key=f"{page_key}_quality"
        )


# ==========================================
# REUSABLE KPI SECTION
# ==========================================

def render_platform_kpis(
    original_data,
    filtered_data,
    platform
):

    metrics = calculate_business_metrics(
        filtered_data
    )

    render_section_header(
        title=f"{platform} Performance Overview",
        description=(
            "Performance indicators based on "
            "the applied filters."
        ),
        icon="📊"
    )

    has_records = (
        metrics["total_reviews"] > 0
    )

    kpis = [

        (
            "Total Demo Reviews",
            f"{len(original_data):,}"
        ),

        (
            "Filtered Reviews",
            f"{metrics['total_reviews']:,}"
        ),

        (
            "Average Rating",
            f"{metrics['average_rating']:.2f} / 5"
            if has_records else "N/A"
        ),

        (
            "Positive Sentiment",
            f"{metrics['positive_percentage']:.1f}%"
            if has_records else "N/A"
        ),

        (
            "Total Products",
            f"{metrics['total_products']:,}"
        ),

        (
            "Total Brands",
            f"{metrics['total_brands']:,}"
        )
    ]

    for start in range(0, len(kpis), 3):

        columns = st.columns(3)

        for column, item in zip(
            columns,
            kpis[start:start + 3]
        ):

            with column:

                st.metric(
                    label=item[0],
                    value=item[1],
                    border=True
                )


# ==========================================
# FILTER SUMMARY
# ==========================================

def render_dashboard_filter_summary(
    summary,
    platform
):

    st.info(
        f"Showing "
        f"{summary['filtered_records']:,} of "
        f"{summary['total_records']:,} "
        f"{platform} demo reviews "
        f"({summary['matched_percentage']:.2f}%)."
    )

    st.progress(
        summary["matched_percentage"] / 100
    )


# ==========================================
# EMPTY DATA STATE
# ==========================================

def render_dashboard_empty_state():

    render_empty_state(
        title="No Matching Reviews",
        message=(
            "No reviews match your "
            "selected filters."
        ),
        icon="🔍",
        instructions=[
            "Select a different category.",
            "Change the selected brand.",
            "Expand the date range.",
            "Remove the search keyword.",
            "Click Reset Filters."
        ]
    )


# ==========================================
# COMMON CHART LAYOUT
# ==========================================

def render_platform_charts(
    data,
    page_key,
    platform
):

    if data.empty:

        return

    platform_color = PLATFORM_COLORS[
        platform
    ]

    render_section_header(
        title="Review Analytics",
        description=(
            "Dynamic analytical visualizations "
            "based on filtered review records."
        ),
        icon="📈"
    )


    # --------------------------------------
    # ROW 1: SENTIMENT AND RATING
    # --------------------------------------

    col1, col2 = st.columns(2)

    with col1:

        sentiment_data = (
            get_sentiment_distribution(data)
        )

        sentiment_chart = px.pie(
            sentiment_data,
            names="Sentiment",
            values="Reviews",
            hole=0.55,
            title="Sentiment Distribution",
            color="Sentiment",
            color_discrete_map=SENTIMENT_COLORS
        )

        st.plotly_chart(
            sentiment_chart,
            width="stretch",
            key=f"{page_key}_sentiment_chart"
        )

    with col2:

        rating_data = (
            get_rating_distribution(data)
        )

        rating_chart = px.bar(
            rating_data,
            x="Rating",
            y="Reviews",
            title="Customer Rating Distribution",
            color_discrete_sequence=[
                platform_color
            ]
        )

        rating_chart.update_xaxes(
            dtick=1
        )

        st.plotly_chart(
            rating_chart,
            width="stretch",
            key=f"{page_key}_rating_chart"
        )


    # --------------------------------------
    # ROW 2: MONTHLY REVIEW TRENDS
    # --------------------------------------

    monthly_data = get_monthly_trends(
        data
    )

    monthly_chart = px.line(
        monthly_data,
        x="month",
        y="total_reviews",
        markers=True,
        title="Monthly Review Trends",
        labels={
            "month": "Month",
            "total_reviews": "Reviews"
        },
        color_discrete_sequence=[
            platform_color
        ]
    )

    monthly_chart.update_xaxes(
        type="category"
    )

    st.plotly_chart(
        monthly_chart,
        width="stretch",
        key=f"{page_key}_monthly_chart"
    )


    # --------------------------------------
    # ROW 3: CATEGORY AND BRAND
    # --------------------------------------

    col3, col4 = st.columns(2)

    with col3:

        category_data = (
            get_category_performance(data)
            .sort_values(
                "total_reviews",
                ascending=True
            )
        )

        category_chart = px.bar(
            category_data,
            x="total_reviews",
            y="category",
            orientation="h",
            title="Category Performance",
            labels={
                "total_reviews": "Reviews",
                "category": "Category"
            },
            color_discrete_sequence=[
                "#7C3AED"
            ]
        )

        st.plotly_chart(
            category_chart,
            width="stretch",
            key=f"{page_key}_category_chart"
        )

    with col4:

        brand_data = (
            get_brand_performance(data)
            .head(10)
            .sort_values(
                "total_reviews",
                ascending=True
            )
        )

        brand_chart = px.bar(
            brand_data,
            x="total_reviews",
            y="brand",
            orientation="h",
            title="Top Brands by Review Volume",
            labels={
                "total_reviews": "Reviews",
                "brand": "Brand"
            },
            color_discrete_sequence=[
                "#38BDF8"
            ]
        )

        st.plotly_chart(
            brand_chart,
            width="stretch",
            key=f"{page_key}_brand_chart"
        )


    # --------------------------------------
    # ROW 4: TOP RATED PRODUCTS
    # --------------------------------------

    product_data = get_top_rated_products(
        data,
        limit=10,
        minimum_reviews=5
    )

    if product_data.empty:

        st.info(
            "No products have at least "
            "five matching reviews."
        )

    else:

        product_chart = px.bar(
            product_data.sort_values(
                "average_rating",
                ascending=True
            ),
            x="average_rating",
            y="product_name",
            orientation="h",
            title="Top Rated Products",
            hover_data=["total_reviews"],
            labels={
                "average_rating": "Average Rating",
                "product_name": "Product"
            },
            color_discrete_sequence=[
                "#22C55E"
            ]
        )

        product_chart.update_xaxes(
            range=[0, 5]
        )

        st.plotly_chart(
            product_chart,
            width="stretch",
            key=f"{page_key}_product_chart"
        )

    st.caption(
        "Product rankings require a minimum "
        "of five matching reviews."
    )


# ==========================================
# AI INSIGHTS PREVIEW
# ==========================================

def render_dashboard_ai_preview(
    dashboard_key
):

    config = get_dashboard_config(
        dashboard_key
    )

    if not config["ai_enabled"]:

        return

    with st.container(border=True):

        st.subheader(
            "✨ AI Business Intelligence"
        )

        st.write(
            "This workspace will provide "
            "AI-generated business summaries, "
            "customer feedback insights and "
            "actionable recommendations."
        )

        st.info(
            "Live Gemini AI integration "
            "is planned for a later phase."
        )


# ==========================================
# REVIEW RECORDS AND CSV DOWNLOAD
# ==========================================

def render_dashboard_records(
    data,
    page_key
):

    config = get_dashboard_config(
        page_key
    )

    render_section_header(
        title="Filtered Review Records",
        description=(
            "Explore matching synthetic "
            "customer review records."
        ),
        icon="📋"
    )

    display_data = data.copy()

    display_data["review_date"] = (
        display_data["review_date"]
        .dt.strftime("%Y-%m-%d")
    )

    st.dataframe(
        display_data,
        width="stretch",
        hide_index=True,
        height=350
    )

    if config["downloads_enabled"]:

        csv_data = display_data.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            label="Download Filtered Reviews",
            data=csv_data,
            file_name=(
                f"{page_key}_demo_reviews.csv"
            ),
            mime="text/csv",
            icon=":material/download:",
            key=f"{page_key}_download_reviews"
        )


# ==========================================
# COMPLETE PLATFORM DASHBOARD
# ==========================================

def render_platform_dashboard(
    dashboard_key
):

    config = get_dashboard_config(
        dashboard_key
    )

    platform = config["platform"]

    if platform not in PLATFORM_COLORS:

        raise ValueError(
            "A supported platform dashboard "
            "is required."
        )

    dashboard_name = config["title"]


    # PAGE HEADER

    render_dashboard_header(
        dashboard_key
    )


    # LOAD AND VALIDATE DATA

    try:

        with dashboard_loading():

            data, validation_report = (
                load_dashboard_data(
                    data_loader=load_shared_demo_data,
                    dashboard_name=dashboard_name
                )
            )

    except Exception as error:

        render_error_panel(
            error,
            module=dashboard_name
        )

        st.stop()


    # DATA QUALITY REPORT

    render_dashboard_quality(
        validation_report,
        dashboard_key
    )


    # SELECT PLATFORM DATA

    platform_data = data[
        data["platform"] == platform
    ].copy()


    # DASHBOARD FILTERS

    try:

        filters = (
            render_dashboard_filters(
                data=platform_data,
                page_key=dashboard_key,
                fixed_platform=platform
            )
        )

        with loading_spinner(
            operation="filters"
        ):

            filtered_data, summary = (
                filter_dashboard_data(
                    data=platform_data,
                    filters=filters,
                    dashboard_name=dashboard_name
                )
            )

    except Exception as error:

        render_error_panel(
            error,
            module=f"{dashboard_name} Filters"
        )

        st.stop()


    # KPI CARDS AND FILTER SUMMARY

    try:

        render_platform_kpis(
            platform_data,
            filtered_data,
            platform
        )

        render_dashboard_filter_summary(
            summary,
            platform
        )

    except Exception as error:

        render_error_panel(
            error,
            module=f"{dashboard_name} Metrics"
        )

        st.stop()


    # EMPTY RESULT HANDLING

    if filtered_data.empty:

        render_dashboard_empty_state()

        render_page_footer(
            dashboard_name
        )

        st.stop()


    # ANALYTICAL CHARTS

    try:

        render_platform_charts(
            filtered_data,
            dashboard_key,
            platform
        )

    except Exception as error:

        render_error_panel(
            error,
            module=f"{dashboard_name} Charts"
        )


    # AI INSIGHTS PREVIEW

    render_dashboard_ai_preview(
        dashboard_key
    )


    # REVIEW RECORDS

    try:

        render_dashboard_records(
            filtered_data,
            dashboard_key
        )

    except Exception as error:

        render_error_panel(
            error,
            module=f"{dashboard_name} Records"
        )


    # PAGE FOOTER

    render_page_footer(
        dashboard_name
    )
