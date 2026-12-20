
"""
ReviewNexus AI
Retry Functionality Demonstration

Development Testing Only
"""

import sys

from pathlib import Path

import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))


from services.exceptions import (
    DatabaseError,
    GeminiAIError,
    ValidationError
)

from services.retry_service import RetryConfig

from components.retry_panel import (
    run_operation_with_feedback,
    render_retry_button
)


st.set_page_config(

    page_title="ReviewNexus AI - Retry Tests",

    page_icon="🧪",

    layout="wide"
)


st.title("ReviewNexus AI — Retry Management Tests")

st.info(
    "Development simulation only. "
    "No real database or Gemini API calls are made."
)


# ==========================================
# TEST CONFIGURATION
# ==========================================

col1, col2 = st.columns(2)

with col1:

    max_attempts = st.number_input(

        "Maximum Attempts",

        min_value=1,

        max_value=5,

        value=3,

        step=1
    )

with col2:

    initial_delay = st.number_input(

        "Initial Retry Delay (Seconds)",

        min_value=0.0,

        max_value=3.0,

        value=1.0,

        step=0.5
    )


config = RetryConfig(

    max_attempts=int(max_attempts),

    initial_delay=float(initial_delay),

    backoff_multiplier=2.0,

    max_delay=10.0
)


# ==========================================
# RETRY SCENARIOS
# ==========================================

scenario = st.selectbox(

    "Select Retry Scenario",

    [
        "Immediate Success",
        "Database Success After One Failure",
        "Gemini Success After Two Failures",
        "Continuous Database Failure",
        "Non-Retryable Validation Error",
        "Unexpected Application Error"
    ]
)


# ==========================================
# SIMULATED OPERATION
# ==========================================

attempt_counter = {"count": 0}


def simulated_operation():

    attempt_counter["count"] += 1

    attempt = attempt_counter["count"]

    if scenario == "Immediate Success":

        return "Operation completed immediately."

    if scenario == "Database Success After One Failure":

        if attempt == 1:

            raise DatabaseError()

        return "Database connection restored."

    if scenario == "Gemini Success After Two Failures":

        if attempt <= 2:

            raise GeminiAIError()

        return "AI insights generated successfully."

    if scenario == "Continuous Database Failure":

        raise DatabaseError()

    if scenario == "Non-Retryable Validation Error":

        raise ValidationError(
            "Invalid customer rating."
        )

    if scenario == "Unexpected Application Error":

        raise RuntimeError(
            "PRIVATE_INTERNAL_TEST_MESSAGE"
        )


# ==========================================
# MANUAL RETRY STATE
# ==========================================

if "demo_retry_manual_requested" not in st.session_state:

    st.session_state.demo_retry_manual_requested = False


def request_manual_retry():

    st.session_state.demo_retry_manual_requested = True


run_requested = st.button(

    "Run Retry Simulation",

    type="primary"
)

manual_requested = (
    st.session_state.demo_retry_manual_requested
)

st.session_state.demo_retry_manual_requested = False


# ==========================================
# EXECUTE SIMULATION
# ==========================================

if run_requested or manual_requested:

    success, result = run_operation_with_feedback(

        operation=simulated_operation,

        operation_name="Retry Simulation",

        config=config
    )

    st.metric(

        "Total Execution Attempts",

        attempt_counter["count"],

        border=True
    )

    if success:

        st.success(result)

    else:

        st.warning(
            "Operation did not complete successfully."
        )

        retryable_scenarios = [
            "Continuous Database Failure",
            "Database Success After One Failure",
            "Gemini Success After Two Failures"
        ]

        if scenario in retryable_scenarios:

            error = (
                GeminiAIError()
                if scenario == "Gemini Success After Two Failures"
                else DatabaseError()
            )

            render_retry_button(

                error=error,

                page_key="demo_retry",

                on_click=request_manual_retry
            )


st.divider()

st.caption(
    "ReviewNexus AI | Development Testing Module"
)
