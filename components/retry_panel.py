
"""
ReviewNexus AI
Reusable Retry Interface

Day 3 - Step 3.6.6
"""

import streamlit as st

from components.error_handler import (
    render_error_panel
)

from services.retry_service import (
    DEFAULT_RETRY_CONFIG,
    execute_with_retry,
    is_retryable_error
)


# ==========================================
# AUTOMATIC RETRY INTERFACE
# ==========================================

def run_operation_with_feedback(
    operation,
    operation_name="Application Operation",
    config=DEFAULT_RETRY_CONFIG
):

    status = st.status(

        f"{operation_name} in progress...",

        expanded=True,

        state="running"
    )

    def show_retry(
        attempt,
        max_attempts,
        delay
    ):

        status.write(
            f"Attempt {attempt}/{max_attempts} failed."
        )

        status.write(
            f"Retrying in {delay:.1f} seconds..."
        )

    try:

        result = execute_with_retry(

            operation=operation,

            config=config,

            operation_name=operation_name,

            on_retry=show_retry
        )

    except Exception as error:

        status.update(

            label=f"{operation_name} failed.",

            state="error",

            expanded=True
        )

        render_error_panel(
            error,
            module=operation_name
        )

        return False, None

    else:

        status.update(

            label=(
                f"{operation_name} "
                "completed successfully."
            ),

            state="complete",

            expanded=False
        )

        return True, result


# ==========================================
# MANUAL RETRY BUTTON
# ==========================================

def render_retry_button(
    error,
    page_key,
    label="Retry Operation",
    on_click=None
):

    if not is_retryable_error(error):

        return False

    return st.button(

        label,

        key=f"{page_key}_retry_operation",

        icon=":material/refresh:",

        type="primary",

        on_click=on_click
    )
