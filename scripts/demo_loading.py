
"""
ReviewNexus AI
Loading Components Demonstration

Development Testing Only
"""

import sys
import time

from pathlib import Path

import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))


from components.loading import (
    dashboard_loading,
    database_loading,
    dataset_loading,
    model_loading,
    ai_loading,
    report_loading,
    create_progress_bar,
    update_progress,
    complete_progress,
    processing_status
)


st.set_page_config(
    page_title="ReviewNexus AI - Loading Tests",
    page_icon="🧪",
    layout="wide"
)


st.title("ReviewNexus AI — Loading Component Tests")

st.warning(
    "Development demonstration only. "
    "All operations below are simulated."
)


# ==========================================
# SPINNER TESTS
# ==========================================

st.header("1. Loading Spinner Tests")

loading_tests = [
    ("Dashboard Loading", dashboard_loading),
    ("Database Loading", database_loading),
    ("Dataset Loading", dataset_loading),
    ("ML Model Loading", model_loading),
    ("Gemini AI Loading", ai_loading),
    ("Report Loading", report_loading)
]

columns = st.columns(3)

for index, (label, loader) in enumerate(
    loading_tests
):

    with columns[index % 3]:

        with st.container(border=True):

            st.subheader(label)

            if st.button(
                f"Test {label}",
                key=f"loading_test_{index}"
            ):

                with loader():

                    time.sleep(2)

                st.success(
                    "Loading test completed."
                )


# ==========================================
# PROGRESS BAR TEST
# ==========================================

st.divider()

st.header("2. Progress Bar Test")

if st.button(
    "Test Dataset Progress",
    key="test_progress"
):

    progress = create_progress_bar(
        0,
        "Initializing dataset processing..."
    )

    for value in range(0, 101, 10):

        update_progress(
            progress,
            value,
            f"Processing dataset... {value}%"
        )

        time.sleep(0.2)

    complete_progress(
        progress,
        "Dataset processing simulation completed."
    )

    st.success("Progress bar test passed.")


# ==========================================
# MULTISTAGE PROCESSING TEST
# ==========================================

st.divider()

st.header("3. Multistage Processing Test")

if st.button(
    "Test Analytics Workflow",
    key="test_workflow"
):

    with processing_status(
        title="Processing analytics workflow...",
        success_message="Analytics workflow completed."
    ) as status:

        stages = [
            "Connecting to database",
            "Loading customer reviews",
            "Validating dataset",
            "Analyzing sentiment",
            "Generating dashboard metrics"
        ]

        for stage in stages:

            status.write(f"Processing: {stage}")

            time.sleep(0.6)

            status.write(f"Completed: {stage}")

    st.success("Workflow simulation passed.")


# ==========================================
# ERROR STATUS TEST
# ==========================================

st.divider()

st.header("4. Error Status Test")

if st.button(
    "Simulate Processing Failure",
    key="test_failure"
):

    try:

        with processing_status(
            title="Testing error handling...",
            error_message="Processing failed as expected."
        ) as status:

            status.write(
                "Simulating a controlled error..."
            )

            time.sleep(1)

            raise RuntimeError(
                "Intentional demonstration error"
            )

    except RuntimeError:

        st.info(
            "Controlled error successfully handled."
        )


st.divider()

st.caption(
    "ReviewNexus AI | Development Testing Module"
)
