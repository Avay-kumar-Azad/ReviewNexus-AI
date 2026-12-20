
"""
ReviewNexus AI
Data Quality Report Component

Day 3 - Step 3.6.5
"""

import pandas as pd
import streamlit as st


def render_validation_report(
    report,
    page_key="validation"
):

    st.header("Dataset Validation Report")

    # ======================================
    # QUALITY KPI CARDS
    # ======================================

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        st.metric(
            "Total Records",
            f"{report['total_records']:,}",
            border=True
        )

    with col2:

        st.metric(
            "Quality Score",
            f"{report['quality_score']:.2f}%",
            border=True
        )

    with col3:

        st.metric(
            "Validation Errors",
            len(report["errors"]),
            border=True
        )

    with col4:

        st.metric(
            "Quality Status",
            report["quality_status"],
            border=True
        )


    # ======================================
    # DATA QUALITY PROGRESS
    # ======================================

    st.progress(
        report["quality_score"] / 100,
        text=(
            f"Data Quality: "
            f"{report['quality_score']:.2f}%"
        )
    )

    if report["is_valid"]:

        st.success(
            "Dataset passed mandatory validation."
        )

    else:

        st.error(
            "Dataset failed validation. "
            "Resolve the reported errors."
        )


    # ======================================
    # VALIDATION METRICS
    # ======================================

    st.subheader("Data Quality Metrics")

    metrics = pd.DataFrame({

        "Validation Check": [
            "Missing Required Columns",
            "Missing Cells",
            "Duplicate Records",
            "Duplicate Review IDs",
            "Invalid Ratings",
            "Invalid Review Dates",
            "Unsupported Platforms",
            "Empty Review Texts"
        ],

        "Issues Detected": [
            len(report["missing_columns"]),
            report["missing_cells"],
            report["duplicate_records"],
            report["duplicate_review_ids"],
            report["invalid_ratings"],
            report["invalid_dates"],
            report["invalid_platforms"],
            report["empty_reviews"]
        ]
    })

    st.dataframe(
        metrics,
        hide_index=True,
        width="stretch"
    )


    # ======================================
    # MISSING VALUE ANALYSIS
    # ======================================

    if report["missing_values"]:

        st.subheader("Missing Values by Column")

        missing_data = pd.DataFrame(
            list(report["missing_values"].items()),
            columns=[
                "Column",
                "Missing Values"
            ]
        )

        st.dataframe(
            missing_data,
            hide_index=True,
            width="stretch"
        )


    # ======================================
    # ERRORS
    # ======================================

    if report["errors"]:

        st.subheader("Validation Errors")

        for error in report["errors"]:

            st.error(error)


    # ======================================
    # WARNINGS
    # ======================================

    if report["warnings"]:

        st.subheader("Validation Warnings")

        for warning in report["warnings"]:

            st.warning(warning)


    # ======================================
    # RECOMMENDATIONS
    # ======================================

    if report["recommendations"]:

        st.subheader(
            "Data Quality Recommendations"
        )

        for index, recommendation in enumerate(
            report["recommendations"],
            start=1
        ):

            st.write(
                f"{index}. {recommendation}"
            )


    # ======================================
    # DOWNLOAD VALIDATION METRICS
    # ======================================

    st.download_button(

        label="Download Validation Metrics",

        data=metrics.to_csv(
            index=False
        ).encode("utf-8"),

        file_name=(
            "reviewnexus_validation_metrics.csv"
        ),

        mime="text/csv",

        icon=":material/download:",

        key=f"{page_key}_download_validation"
    )
