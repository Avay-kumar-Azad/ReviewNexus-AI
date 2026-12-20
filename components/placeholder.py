
"""
ReviewNexus AI
Standardized Placeholder Page Renderer
"""

from components.page_registry import (
    get_page_metadata
)

from components.page_layout import (
    render_page_header,
    render_section_header,
    render_empty_state,
    render_feature_overview,
    render_development_notice,
    render_page_footer
)


def render_placeholder_page(page_key):
    """Render a registered development page."""

    metadata = get_page_metadata(page_key)

    # ======================================
    # PAGE HEADER
    # ======================================

    render_page_header(
        title=metadata["title"],
        description=metadata["description"],
        section=metadata["section"],
        icon=metadata["icon"],
        status="Under Development"
    )

    # ======================================
    # DEVELOPMENT NOTICE
    # ======================================

    render_development_notice()

    # ======================================
    # FEATURE OVERVIEW
    # ======================================

    render_section_header(
        title="Planned Capabilities",
        description=(
            "Features scheduled for upcoming "
            "development phases."
        )
    )

    render_feature_overview(
        features=metadata["features"],
        columns=2
    )

    # ======================================
    # DEVELOPMENT EMPTY STATE
    # ======================================

    render_section_header(
        title="Workspace Status"
    )

    if metadata["section"] == "Analytical Intelligence":

        render_empty_state(
            title="Awaiting Dataset Integration",
            message=(
                "Analytical results will become available "
                "after dataset preparation and PostgreSQL "
                "integration."
            ),
            icon="📊",
            instructions=[
                "Collect and validate review datasets.",
                "Clean and transform review data.",
                "Connect the analytical database."
            ]
        )

    elif metadata["section"] == "Generative AI":

        render_empty_state(
            title="Awaiting AI Integration",
            message=(
                "Live AI functionality will be available "
                "after Google Gemini integration."
            ),
            icon="✨",
            instructions=[
                "Prepare analytical data.",
                "Configure Gemini API securely.",
                "Implement evidence-based AI services."
            ]
        )

    else:

        render_empty_state(
            title="Module Under Development",
            message=(
                "This module will be implemented "
                "during its scheduled development phase."
            ),
            icon="🛠️"
        )

    # ======================================
    # PAGE FOOTER
    # ======================================

    render_page_footer(
        page_name=metadata["title"]
    )
