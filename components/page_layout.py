
"""
ReviewNexus AI
Reusable Professional Page Layout Components

Day 3 - Step 3.2
"""

import streamlit as st


# ==========================================
# 1. BREADCRUMB NAVIGATION
# ==========================================

def render_breadcrumb(
    section,
    page_name
):
    """Display the current page location."""

    st.caption(
        f"Home / {section} / {page_name}"
    )


# ==========================================
# 2. PROFESSIONAL PAGE HEADER
# ==========================================

def render_page_header(
    title,
    description,
    section="Workspace",
    icon="📊",
    status=None
):
    """Render a standardized page header."""

    render_breadcrumb(
        section=section,
        page_name=title
    )

    st.title(f"{icon} {title}")

    st.write(description)

    if status:

        st.caption(
            f"Development Status: {status}"
        )

    st.divider()


# ==========================================
# 3. SECTION HEADER
# ==========================================

def render_section_header(
    title,
    description=None,
    icon=None
):
    """Render a reusable section heading."""

    if icon:

        st.header(f"{icon} {title}")

    else:

        st.header(title)

    if description:

        st.caption(description)


# ==========================================
# 4. EMPTY STATE
# ==========================================

def render_empty_state(
    title="No Data Available",
    message="Data will be available soon.",
    icon="📂",
    instructions=None
):
    """Display a professional empty state."""

    with st.container(border=True):

        st.subheader(f"{icon} {title}")

        st.write(message)

        if instructions:

            st.markdown("**Next steps:**")

            for instruction in instructions:

                st.write(f"• {instruction}")


# ==========================================
# 5. FEATURE OVERVIEW
# ==========================================

def render_feature_overview(
    features,
    columns=2
):
    """Display planned features in a card grid."""

    if not features:

        return

    columns = max(1, columns)

    for start in range(
        0,
        len(features),
        columns
    ):

        row = st.columns(columns)

        current_features = features[
            start:start + columns
        ]

        for column, feature in zip(
            row,
            current_features
        ):

            with column:

                with st.container(border=True):

                    icon = feature.get(
                        "icon",
                        "📊"
                    )

                    title = feature.get(
                        "title",
                        "Feature"
                    )

                    description = feature.get(
                        "description",
                        ""
                    )

                    st.subheader(
                        f"{icon} {title}"
                    )

                    st.write(description)


# ==========================================
# 6. INFORMATION PANEL
# ==========================================

def render_information_panel(
    message,
    level="info"
):
    """Display consistent informational messages."""

    if level == "success":

        st.success(message)

    elif level == "warning":

        st.warning(message)

    elif level == "error":

        st.error(message)

    else:

        st.info(message)


# ==========================================
# 7. DEVELOPMENT NOTICE
# ==========================================

def render_development_notice(
    message=None
):
    """Explain the current development stage."""

    default_message = (
        "This page is currently under development. "
        "Full functionality will be implemented "
        "during upcoming project phases."
    )

    st.info(
        message or default_message
    )


# ==========================================
# 8. STANDARD PAGE FOOTER
# ==========================================

def render_page_footer(
    page_name
):
    """Render a consistent project footer."""

    st.divider()

    col1, col2 = st.columns([2, 1])

    with col1:

        st.caption(
            f"ReviewNexus AI | {page_name}"
        )

    with col2:

        st.caption(
            "Version 0.1.0 | Development Edition"
        )

    st.caption(
        "Turn Reviews Into Intelligence."
    )
