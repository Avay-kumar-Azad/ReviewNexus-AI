
"""
ReviewNexus AI
Error Handling Demonstration

Development Testing Only
"""

import sys

from pathlib import Path

import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))


from components.error_handler import (
    render_database_error,
    render_dataset_error,
    render_validation_error,
    render_no_data_error,
    render_model_error,
    render_ai_error,
    render_authentication_error,
    render_authorization_error,
    render_configuration_error,
    render_report_error,
    render_service_error,
    render_unexpected_error
)


st.set_page_config(
    page_title="ReviewNexus AI - Error Tests",
    page_icon="🧪",
    layout="wide"
)


st.title("ReviewNexus AI — Error Handling Tests")

st.info(
    "All errors on this page are intentional "
    "development simulations."
)


# ==========================================
# ERROR TEST REGISTRY
# ==========================================

ERROR_TESTS = [
    (
        "Database Connection Error",
        render_database_error
    ),
    (
        "Dataset Processing Error",
        render_dataset_error
    ),
    (
        "Validation Error",
        lambda: render_validation_error(
            "Customer rating must be between 1 and 5."
        )
    ),
    (
        "Empty Data State",
        render_no_data_error
    ),
    (
        "Machine Learning Error",
        render_model_error
    ),
    (
        "Gemini AI Error",
        render_ai_error
    ),
    (
        "Authentication Error",
        render_authentication_error
    ),
    (
        "Authorization Error",
        render_authorization_error
    ),
    (
        "Configuration Error",
        render_configuration_error
    ),
    (
        "Report Generation Error",
        render_report_error
    ),
    (
        "External Service Error",
        render_service_error
    ),
    (
        "Unexpected Application Error",
        lambda: render_unexpected_error(
            RuntimeError(
                "PRIVATE_INTERNAL_TEST_MESSAGE"
            )
        )
    )
]


# ==========================================
# ERROR TEST INTERFACE
# ==========================================

st.header("Select Error Simulation")

selected_error = st.selectbox(
    "Error Type",
    options=[
        name for name, function in ERROR_TESTS
    ]
)

if st.button(
    "Simulate Selected Error",
    type="primary",
    icon=":material/bug_report:"
):

    for name, function in ERROR_TESTS:

        if name == selected_error:

            function()

            break

    st.success(
        "Error panel rendered successfully."
    )


st.divider()

st.caption(
    "ReviewNexus AI | Development Testing Module"
)
