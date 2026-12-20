
"""
ReviewNexus AI
Professional Sidebar Component

Day 3 - Step 3.3
"""

import streamlit as st

from config import APP_VERSION

from components.navigation import build_navigation


# ==========================================
# CENTRALIZED APPLICATION NAVIGATION
# ==========================================

def create_navigation():
    """Create centralized navigation for all 16 pages."""

    return build_navigation()


# ==========================================
# PROFESSIONAL SIDEBAR FOOTER
# ==========================================

def render_sidebar_footer():
    """Display reusable sidebar information."""

    with st.sidebar:

        st.divider()

        st.markdown("**Supported Platforms**")

        st.markdown("🟠 Amazon")
        st.markdown("🔵 Flipkart")

        st.divider()

        st.markdown("**Application Information**")

        st.caption(f"Version {APP_VERSION}")

        st.caption("Development Edition")

        st.caption("ReviewNexus AI © 2026")

        st.caption("Turn Reviews Into Intelligence.")
