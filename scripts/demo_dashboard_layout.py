
"""
ReviewNexus AI
Common Dashboard Layout Demonstration

Day 3 - Step 3.7.4
"""

import sys

from pathlib import Path

PROJECT_ROOT = (
    Path(__file__).resolve().parents[1]
)

sys.path.insert(
    0,
    str(PROJECT_ROOT)
)

import streamlit as st

from components.dashboard_layout import (
    render_platform_dashboard
)


st.set_page_config(
    page_title="ReviewNexus AI - Layout Demo",
    page_icon="📊",
    layout="wide"
)


st.sidebar.title(
    "ReviewNexus AI"
)

st.sidebar.caption(
    "Common Dashboard Layout Demo"
)


selected_platform = st.sidebar.radio(
    "Select Platform",
    options=[
        "Amazon",
        "Flipkart"
    ]
)


st.sidebar.info(
    "This is a development test page. "
    "The main website is unchanged."
)


dashboard_key = (
    selected_platform.lower()
)


render_platform_dashboard(
    dashboard_key
)
