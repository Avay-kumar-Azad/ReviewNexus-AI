
"""
ReviewNexus AI
Reusable Loading Components

Day 3 - Step 3.6.3
"""

from contextlib import contextmanager

import streamlit as st


# ==========================================
# LOADING MESSAGE REGISTRY
# ==========================================

LOADING_MESSAGES = {
    "dashboard": "Loading dashboard analytics...",
    "database": "Retrieving records from PostgreSQL...",
    "dataset": "Processing review dataset...",
    "filters": "Applying dashboard filters...",
    "sentiment": "Analyzing customer sentiment...",
    "complaints": "Identifying customer complaints...",
    "model": "Running machine learning prediction...",
    "ai": "Generating AI-powered business insights...",
    "report": "Preparing analytical report...",
    "upload": "Uploading and validating dataset...",
    "authentication": "Verifying account information..."
}


# ==========================================
# GET LOADING MESSAGE
# ==========================================

def get_loading_message(operation):

    return LOADING_MESSAGES.get(
        operation,
        "Processing your request..."
    )


# ==========================================
# REUSABLE LOADING SPINNER
# ==========================================

@contextmanager
def loading_spinner(
    operation="dashboard",
    message=None,
    show_time=True
):

    loading_message = (
        message or get_loading_message(operation)
    )

    with st.spinner(
        loading_message,
        show_time=show_time
    ):

        yield


# ==========================================
# PROGRESS BAR COMPONENT
# ==========================================

def create_progress_bar(
    initial_value=0,
    message="Initializing process..."
):

    if not 0 <= initial_value <= 100:

        raise ValueError(
            "Progress must be between 0 and 100."
        )

    return st.progress(
        initial_value,
        text=message
    )


# ==========================================
# UPDATE PROGRESS
# ==========================================

def update_progress(
    progress_bar,
    value,
    message=None
):

    if not 0 <= value <= 100:

        raise ValueError(
            "Progress must be between 0 and 100."
        )

    progress_bar.progress(
        value,
        text=message or f"Processing... {value}%"
    )


# ==========================================
# COMPLETE PROGRESS
# ==========================================

def complete_progress(
    progress_bar,
    message="Processing completed successfully."
):

    progress_bar.progress(
        100,
        text=message
    )


# ==========================================
# REMOVE PROGRESS BAR
# ==========================================

def clear_progress(progress_bar):

    progress_bar.empty()


# ==========================================
# MULTISTAGE PROCESSING STATUS
# ==========================================

@contextmanager
def processing_status(
    title="Processing request...",
    success_message="Processing completed.",
    error_message="Processing failed.",
    expanded=True
):

    status = st.status(
        title,
        expanded=expanded,
        state="running"
    )

    try:

        yield status

    except Exception:

        status.update(
            label=error_message,
            state="error",
            expanded=True
        )

        raise

    else:

        status.update(
            label=success_message,
            state="complete",
            expanded=False
        )


# ==========================================
# DATABASE LOADING
# ==========================================

def database_loading():

    return loading_spinner(
        operation="database"
    )


# ==========================================
# DATASET LOADING
# ==========================================

def dataset_loading():

    return loading_spinner(
        operation="dataset"
    )


# ==========================================
# DASHBOARD LOADING
# ==========================================

def dashboard_loading():

    return loading_spinner(
        operation="dashboard"
    )


# ==========================================
# MACHINE LEARNING LOADING
# ==========================================

def model_loading():

    return loading_spinner(
        operation="model"
    )


# ==========================================
# GEMINI AI LOADING
# ==========================================

def ai_loading():

    return loading_spinner(
        operation="ai"
    )


# ==========================================
# REPORT GENERATION LOADING
# ==========================================

def report_loading():

    return loading_spinner(
        operation="report"
    )
