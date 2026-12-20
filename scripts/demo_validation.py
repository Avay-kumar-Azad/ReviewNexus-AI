
"""
ReviewNexus AI
Dataset Validation Demonstration

Development Testing Only
"""

import sys

from pathlib import Path

import pandas as pd
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))


from components.filter_demo_data import (
    generate_filter_demo_data
)

from components.loading import dataset_loading

from components.validation_report import (
    render_validation_report
)

from components.error_handler import (
    render_error_panel
)

from services.validation_service import (
    validate_dataset
)


st.set_page_config(
    page_title="ReviewNexus AI - Validation Tests",
    page_icon="🧪",
    layout="wide"
)


st.title("ReviewNexus AI — Dataset Validation")

st.info(
    "Development demonstration using synthetic "
    "customer review records."
)


# ==========================================
# GENERATE TEST DATASET
# ==========================================

@st.cache_data
def load_demo_dataset():

    return generate_filter_demo_data(
        total_reviews=1000,
        seed=42
    )


# ==========================================
# VALIDATION SCENARIOS
# ==========================================

scenarios = [
    "Clean Dataset",
    "Missing Required Column",
    "Missing Values",
    "Duplicate Records",
    "Duplicate Review IDs",
    "Invalid Ratings",
    "Invalid Review Dates",
    "Unsupported Platform",
    "Empty Review Text",
    "Multiple Data Quality Issues",
    "Empty Dataset"
]

scenario = st.selectbox(
    "Select Validation Scenario",
    scenarios
)


# ==========================================
# PREPARE TEST SCENARIO
# ==========================================

data = load_demo_dataset().copy()

if scenario == "Missing Required Column":

    data = data.drop(
        columns=["review_text"]
    )

elif scenario == "Missing Values":

    data.loc[0:9, "brand"] = None

elif scenario == "Duplicate Records":

    data = pd.concat(
        [data, data.head(20)],
        ignore_index=True
    )

elif scenario == "Duplicate Review IDs":

    data.loc[1, "review_id"] = (
        data.loc[0, "review_id"]
    )

    data.loc[1, "platform"] = (
        data.loc[0, "platform"]
    )

elif scenario == "Invalid Ratings":

    data.loc[0:9, "rating"] = 7

elif scenario == "Invalid Review Dates":

    data["review_date"] = (
        data["review_date"].astype("string")
    )

    data.loc[0:9, "review_date"] = (
        "invalid-date"
    )

elif scenario == "Unsupported Platform":

    data.loc[0:9, "platform"] = "Unknown"

elif scenario == "Empty Review Text":

    data.loc[0:9, "review_text"] = ""

elif scenario == "Multiple Data Quality Issues":

    data.loc[0:9, "brand"] = None

    data.loc[10:19, "rating"] = 8

    data.loc[20:29, "platform"] = "Unknown"

    data.loc[30:39, "review_text"] = ""

    data = pd.concat(
        [data, data.head(20)],
        ignore_index=True
    )

elif scenario == "Empty Dataset":

    data = data.iloc[0:0].copy()


# ==========================================
# DATASET PREVIEW
# ==========================================

st.subheader("Dataset Preview")

st.caption(
    f"Rows: {len(data):,} | "
    f"Columns: {len(data.columns)}"
)

st.dataframe(
    data.head(10),
    hide_index=True,
    width="stretch"
)


# ==========================================
# RUN DATASET VALIDATION
# ==========================================

if st.button(
    "Validate Dataset",
    type="primary",
    icon=":material/fact_check:"
):

    try:

        with dataset_loading():

            report = validate_dataset(data)

    except Exception as error:

        render_error_panel(
            error,
            module="Dataset Validation"
        )

    else:

        render_validation_report(
            report,
            page_key="demo_validation"
        )


st.divider()

st.caption(
    "ReviewNexus AI | Development Testing Module"
)
