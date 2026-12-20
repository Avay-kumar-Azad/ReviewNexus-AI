"""Register only the isolated demo. Legacy page modules remain source references."""

import streamlit as st

st.set_page_config(page_title="ReviewNexus AI | Synthetic demo", layout="wide")
demo = st.Page("demo_dashboard.py", title="Synthetic demo", default=True)
st.navigation([demo], position="hidden").run()
