
"""
ReviewNexus AI
Day 5 - Missing Value Handling Service
"""

import pandas as pd

from services.etl.etl_config import (
    load_etl_config,
    get_expected_columns
)

from services.exceptions import ValidationError
from services.logger_service import get_logger


logger = get_logger("ETL.MissingValues")


CRITICAL_FIELDS = [
    "review_id",
    "platform"
]

REJECTION_CANDIDATE_FIELDS = [
    "product_id",
    "product_name",
    "review_text",
    "rating"
]

RECOVERABLE_FIELDS = [
    "category",
    "brand"
]


# ==================================================
# 1. DETECT MISSING VALUES
# ==================================================

def detect_missing_values(series):

    text = series.astype("string")

    return (
        text.isna()
        | text.str.strip().eq("").fillna(False)
    )


# ==================================================
# 2. VALIDATE INPUT DATA
# ==================================================

def validate_input(data):

    if not isinstance(data, pd.DataFrame):

        raise ValidationError(
            "Input must be a Pandas DataFrame."
        )

    if data.empty:

        raise ValidationError(
            "Input dataset is empty."
        )

    if data.columns.tolist() != get_expected_columns():

        raise ValidationError(
            "Invalid missing value service schema."
        )

    return True


# ==================================================
# 3. NORMALIZE EMPTY VALUES
# ==================================================

def normalize_missing_values(data):

    validate_input(data)

    result = data.copy(deep=True)

    for column in result.columns:

        result[column] = (
            result[column].astype("string")
        )

        mask = detect_missing_values(
            result[column]
        )

        result.loc[column_mask := mask, column] = pd.NA

    return result


# ==================================================
# 4. CLASSIFY MISSING FIELDS
# ==================================================

def classify_missing_field(platform, column):

    config = load_etl_config()

    if column in CRITICAL_FIELDS:

        return "Critical"

    if column in REJECTION_CANDIDATE_FIELDS:

        return "Required"

    if column in RECOVERABLE_FIELDS:

        return "Recoverable"

    if (
        platform == "Flipkart"
        and column in config[
            "flipkart_unavailable_fields"
        ]
    ):

        return "Expected Unavailable"

    return "Optional"


# ==================================================
# 5. DETERMINE TREATMENT
# ==================================================

def get_treatment(classification):

    treatments = {
        "Critical": "Stop pipeline and investigate",
        "Required": "Flag for rejection review",
        "Recoverable": "Attempt evidence-based recovery",
        "Expected Unavailable": "Preserve NULL",
        "Optional": "Preserve NULL"
    }

    return treatments[classification]


# ==================================================
# 6. PLATFORM MISSING VALUE ANALYSIS
# ==================================================

def analyze_missing_values(data):

    validate_input(data)

    records = []

    for platform in ["Amazon", "Flipkart"]:

        subset = data[
            data["platform"].eq(platform).fillna(False)
        ]

        total = len(subset)

        for column in data.columns:

            missing = int(
                detect_missing_values(
                    subset[column]
                ).sum()
            )

            classification = classify_missing_field(
                platform,
                column
            )

            percentage = (
                round(missing / total * 100, 2)
                if total else 0.0
            )

            records.append({
                "platform": platform,
                "column": column,
                "total_records": total,
                "available_values": total - missing,
                "missing_values": missing,
                "missing_percentage": percentage,
                "classification": classification,
                "treatment": get_treatment(
                    classification
                )
            })

    return pd.DataFrame(records)


# ==================================================
# 7. IDENTIFY AFFECTED RECORDS
# ==================================================

def identify_affected_records(data, fields):

    validate_input(data)

    records = []

    for field in fields:

        mask = detect_missing_values(
            data[field]
        )

        affected = data.loc[
            mask,
            ["review_id", "platform"]
        ].copy()

        affected["missing_field"] = field

        affected["classification"] = (
            "Critical"
            if field in CRITICAL_FIELDS
            else "Required"
            if field in REJECTION_CANDIDATE_FIELDS
            else "Recoverable"
        )

        records.append(affected)

    return pd.concat(
        records,
        ignore_index=True
    )


# ==================================================
# 8. COMPLETENESS CALCULATION
# ==================================================

def calculate_completeness(data):

    config = load_etl_config()

    results = {}

    for platform in ["Amazon", "Flipkart"]:

        subset = data[
            data["platform"].eq(platform).fillna(False)
        ]

        columns = list(data.columns)

        if platform == "Flipkart":

            columns = [
                column
                for column in columns
                if column not in config[
                    "flipkart_unavailable_fields"
                ]
            ]

        total_cells = len(subset) * len(columns)

        missing_cells = sum(
            int(
                detect_missing_values(
                    subset[column]
                ).sum()
            )
            for column in columns
        )

        completeness = (
            round(
                (total_cells - missing_cells)
                / total_cells * 100,
                2
            )
            if total_cells else None
        )

        results[platform] = {
            "evaluated_columns": len(columns),
            "total_cells": total_cells,
            "missing_cells": missing_cells,
            "completeness_percentage": completeness
        }

    return results


# ==================================================
# 9. COMPLETE MISSING VALUE WORKFLOW
# ==================================================

def handle_missing_values(data):

    validate_input(data)

    logger.info(
        "Missing value treatment started."
    )

    normalized = normalize_missing_values(data)

    critical = identify_affected_records(
        normalized,
        CRITICAL_FIELDS
    )

    if not critical.empty:

        raise ValidationError(
            "Missing critical identifiers detected."
        )

    valid_platforms = normalized[
        "platform"
    ].isin(["Amazon", "Flipkart"])

    if not valid_platforms.all():

        raise ValidationError(
            "Invalid platform values detected."
        )

    analysis = analyze_missing_values(
        normalized
    )

    rejection_candidates = identify_affected_records(
        normalized,
        REJECTION_CANDIDATE_FIELDS
    )

    recoverable_records = identify_affected_records(
        normalized,
        RECOVERABLE_FIELDS
    )

    completeness = calculate_completeness(
        normalized
    )

    missing_before = sum(
        int(detect_missing_values(data[c]).sum())
        for c in data.columns
    )

    missing_after = int(
        normalized.isna().sum().sum()
    )

    if len(normalized) != len(data):

        raise ValidationError(
            "Unexpected record loss detected."
        )

    if missing_before != missing_after:

        raise ValidationError(
            "Missing value reconciliation failed."
        )

    summary = {
        "input_records": len(data),
        "output_records": len(normalized),
        "total_columns": len(normalized.columns),
        "missing_cells_before": missing_before,
        "missing_cells_after": missing_after,
        "critical_missing_issues": len(critical),
        "rejection_candidate_issues": len(
            rejection_candidates
        ),
        "rejection_candidate_records": int(
            rejection_candidates[
                "review_id"
            ].nunique()
        ),
        "recoverable_field_issues": len(
            recoverable_records
        ),
        "recoverable_records": int(
            recoverable_records[
                "review_id"
            ].nunique()
        ),
        "platform_completeness": completeness,
        "records_removed": 0,
        "fabricated_values": 0,
        "missing_value_handling_completed": True,
        "final_transformation_completed": False
    }

    logger.info(
        "Missing value treatment completed. Rows: %s",
        len(normalized)
    )

    return {
        "data": normalized,
        "analysis": analysis,
        "rejection_candidates": rejection_candidates,
        "recoverable_records": recoverable_records,
        "summary": summary
    }
