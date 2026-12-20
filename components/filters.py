
"""
ReviewNexus AI
Reusable Persistent Dashboard Filters

Day 3 - Step 3.5
Centralized Session State Integration
"""

import pandas as pd
import streamlit as st

from services.filter_service import (
    prepare_filter_data,
    get_filter_options
)

from components.session_manager import (
    SessionManager
)


# ==========================================
# DEFAULT FILTER VALUES
# ==========================================

def get_default_filters(
    data,
    fixed_platform=None
):

    data = prepare_filter_data(data)

    dates = data["review_date"].dropna()

    return {
        "platform": fixed_platform,
        "category": None,
        "brand": None,
        "product_name": None,
        "start_date": (
            dates.min().date()
            if not dates.empty else None
        ),
        "end_date": (
            dates.max().date()
            if not dates.empty else None
        ),
        "rating": None,
        "sentiment": None,
        "search": ""
    }


# ==========================================
# WIDGET KEY MANAGEMENT
# ==========================================

def get_widget_key(page_key, field):

    return f"{page_key}_filter_{field}"


# ==========================================
# RESTORE SAVED FILTERS
# ==========================================

def restore_filter_state(page_key, defaults):

    saved = SessionManager.get_filters(
        page_key
    )

    draft = {
        **defaults,
        **saved["draft_filters"]
    }

    applied = {
        **defaults,
        **saved["applied_filters"]
    }

    for field, value in draft.items():

        key = get_widget_key(
            page_key,
            field
        )

        if key not in st.session_state:

            st.session_state[key] = value

    return draft, applied


# ==========================================
# RESET FILTERS
# ==========================================

def reset_filter_state(page_key, defaults):

    for field, value in defaults.items():

        key = get_widget_key(
            page_key,
            field
        )

        st.session_state[key] = value

    SessionManager.save_filters(
        page_key,
        defaults,
        defaults
    )

    SessionManager.log_activity(
        action="Dashboard filters reset",
        page=page_key
    )


# ==========================================
# REUSABLE SELECTBOX
# ==========================================

def render_filter_selectbox(
    label,
    field,
    options,
    all_label,
    page_key
):

    key = get_widget_key(
        page_key,
        field
    )

    # Use a visible string for the All option.
    # Convert it back to None for filter logic.

    all_option = f"__all_{field}__"

    available_options = [
        all_option,
        *options
    ]

    current = st.session_state.get(key)

    if current is None:

        st.session_state[key] = all_option

    elif current not in available_options:

        st.session_state[key] = all_option

    selected = st.selectbox(
        label,
        options=available_options,
        format_func=lambda value: (
            all_label
            if value == all_option
            else str(value)
        ),
        key=key
    )

    return (
        None
        if selected == all_option
        else selected
    )


# ==========================================
# MAIN DASHBOARD FILTER COMPONENT
# ==========================================

def render_dashboard_filters(
    data,
    page_key,
    fixed_platform=None
):

    SessionManager.initialize()

    prepared = prepare_filter_data(data)

    if fixed_platform is not None:

        prepared = prepared[
            prepared["platform"].eq(
                fixed_platform
            )
        ].copy()

    defaults = get_default_filters(
        prepared,
        fixed_platform
    )

    draft, applied = restore_filter_state(
        page_key,
        defaults
    )

    if fixed_platform is not None:

        applied["platform"] = fixed_platform

    def widget_key(field):

        return get_widget_key(
            page_key,
            field
        )

    # ======================================
    # FILTER PANEL
    # ======================================

    with st.expander(
        "Dashboard Filters",
        expanded=True,
        icon=":material/filter_alt:"
    ):

        st.caption(
            "Customize your analytical workspace."
        )

        st.button(
            "Reset Filters",
            key=f"{page_key}_reset_filters",
            icon=":material/restart_alt:",
            on_click=reset_filter_state,
            args=(page_key, defaults)
        )

        # ==================================
        # PLATFORM AND CATEGORY
        # ==================================

        col1, col2 = st.columns(2)

        with col1:

            if fixed_platform is not None:

                st.markdown("**Platform**")
                st.write(fixed_platform)

                platform = fixed_platform

            else:

                platform = render_filter_selectbox(
                    label="Platform",
                    field="platform",
                    options=get_filter_options(
                        prepared,
                        "platform"
                    ),
                    all_label="All Platforms",
                    page_key=page_key
                )

        platform_data = prepared

        if platform is not None:

            platform_data = prepared[
                prepared["platform"].eq(platform)
            ]

        with col2:

            category = render_filter_selectbox(
                label="Product Category",
                field="category",
                options=get_filter_options(
                    platform_data,
                    "category"
                ),
                all_label="All Categories",
                page_key=page_key
            )

        category_data = platform_data

        if category is not None:

            category_data = platform_data[
                platform_data["category"].eq(
                    category
                )
            ]

        # ==================================
        # BRAND AND PRODUCT
        # ==================================

        col3, col4 = st.columns(2)

        with col3:

            brand = render_filter_selectbox(
                label="Brand",
                field="brand",
                options=get_filter_options(
                    category_data,
                    "brand"
                ),
                all_label="All Brands",
                page_key=page_key
            )

        brand_data = category_data

        if brand is not None:

            brand_data = category_data[
                category_data["brand"].eq(brand)
            ]

        with col4:

            product = render_filter_selectbox(
                label="Product",
                field="product_name",
                options=get_filter_options(
                    brand_data,
                    "product_name"
                ),
                all_label="All Products",
                page_key=page_key
            )

        # ==================================
        # DATE RANGE
        # ==================================

        col5, col6 = st.columns(2)

        with col5:

            start_date = st.date_input(
                "Start Date",
                value=None,
                key=widget_key("start_date")
            )

        with col6:

            end_date = st.date_input(
                "End Date",
                value=None,
                key=widget_key("end_date")
            )

        # ==================================
        # RATING AND SENTIMENT
        # ==================================

        col7, col8 = st.columns(2)

        with col7:

            rating = render_filter_selectbox(
                label="Customer Rating",
                field="rating",
                options=[5, 4, 3, 2, 1],
                all_label="All Ratings",
                page_key=page_key
            )

        with col8:

            sentiment = render_filter_selectbox(
                label="Sentiment",
                field="sentiment",
                options=get_filter_options(
                    prepared,
                    "sentiment"
                ),
                all_label="All Sentiments",
                page_key=page_key
            )

        # ==================================
        # KEYWORD SEARCH
        # ==================================

        search = st.text_input(
            "Search Reviews or Products",
            placeholder=(
                "Enter product, brand or review keyword"
            ),
            key=widget_key("search")
        )

        # ==================================
        # CURRENT DRAFT FILTERS
        # ==================================

        current_filters = {
            "platform": platform,
            "category": category,
            "brand": brand,
            "product_name": product,
            "start_date": start_date,
            "end_date": end_date,
            "rating": rating,
            "sentiment": sentiment,
            "search": search
        }

        # ==================================
        # VALIDATE DATE RANGE
        # ==================================

        invalid_dates = (
            start_date is not None
            and end_date is not None
            and start_date > end_date
        )

        if invalid_dates:

            st.error(
                "Start Date cannot be after End Date."
            )

        # ==================================
        # APPLY FILTERS
        # ==================================

        if st.button(
            "Apply Filters",
            type="primary",
            icon=":material/filter_alt:",
            key=f"{page_key}_apply_filters",
            disabled=invalid_dates
        ):

            applied = current_filters.copy()

            SessionManager.log_activity(
                action="Dashboard filters applied",
                page=page_key
            )

            st.success(
                "Filters applied successfully."
            )

        # ==================================
        # SAVE PERSISTENT FILTER STATE
        # ==================================

        SessionManager.save_filters(
            page_key,
            current_filters,
            applied
        )

        if current_filters != applied:

            st.info(
                "You have unapplied filter changes. "
                "Click Apply Filters to update results."
            )

        else:

            st.caption(
                "Dashboard filters are up to date."
            )

    return applied.copy()
