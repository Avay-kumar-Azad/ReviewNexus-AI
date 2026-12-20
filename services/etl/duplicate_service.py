
"""
ReviewNexus AI
Day 5 - Duplicate Feedback Investigation Service
"""

import hashlib
import json

import pandas as pd

from services.etl.etl_config import get_expected_columns

from services.etl.missing_value_service import (
    detect_missing_values
)

from services.exceptions import ValidationError
from services.logger_service import get_logger


logger = get_logger("ETL.Duplicates")


AMAZON_MATCH_FIELDS = [
    "product_id",
    "customer_id",
    "review_timestamp",
    "review_title",
    "review_text",
    "rating"
]

FLIPKART_MATCH_FIELDS = [
    "product_id",
    "review_title",
    "review_text",
    "rating"
]

AMAZON_REQUIRED_EVIDENCE = [
    "product_id",
    "customer_id",
    "review_timestamp",
    "review_text",
    "rating"
]

FLIPKART_REQUIRED_EVIDENCE = [
    "product_id",
    "review_text",
    "rating"
]

REPORT_COLUMNS = [
    "review_id",
    "platform",
    "product_id",
    "duplicate_group_id",
    "group_size",
    "confidence",
    "recommended_action"
]


# 1. Input validation

def validate_input(data):

    if not isinstance(data, pd.DataFrame):
        raise ValidationError(
            "Input must be a DataFrame."
        )

    if data.empty:
        raise ValidationError(
            "Input dataset is empty."
        )

    if data.columns.tolist() != get_expected_columns():
        raise ValidationError(
            "Invalid duplicate service schema."
        )

    if detect_missing_values(data["review_id"]).any():
        raise ValidationError(
            "Missing review IDs detected."
        )

    if not data["platform"].isin(
        ["Amazon", "Flipkart"]
    ).all():
        raise ValidationError(
            "Invalid platform detected."
        )

    return True


# 2. Duplicate review identifiers

def detect_duplicate_review_ids(data):

    mask = data["review_id"].duplicated(
        keep=False
    )

    return data.loc[
        mask,
        ["review_id", "platform", "product_id"]
    ].copy()


# 3. Stable duplicate group identifier

def generate_group_id(platform, values):

    normalized = [
        None if pd.isna(value) else str(value)
        for value in values
    ]

    payload = json.dumps(
        [platform, normalized],
        ensure_ascii=False,
        separators=(",", ":")
    )

    digest = hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()

    return f"DUP_{digest[:24]}"


# 4. Platform-specific duplicate detection

def detect_platform_duplicates(data, platform):

    if platform == "Amazon":

        fields = AMAZON_MATCH_FIELDS
        required = AMAZON_REQUIRED_EVIDENCE
        confidence = "High-confidence candidate"

    elif platform == "Flipkart":

        fields = FLIPKART_MATCH_FIELDS
        required = FLIPKART_REQUIRED_EVIDENCE
        confidence = "Potential duplicate"

    else:

        raise ValidationError(
            "Unsupported platform."
        )

    subset = data.loc[
        data["platform"] == platform
    ].copy()

    # Exclude records without sufficient evidence.

    eligible = pd.Series(
        True,
        index=subset.index
    )

    for field in required:

        eligible &= ~detect_missing_values(
            subset[field]
        )

    subset = subset.loc[eligible].copy()

    # Keep every member of a candidate group.

    duplicate_mask = subset.duplicated(
        subset=fields,
        keep=False
    )

    candidates = subset.loc[
        duplicate_mask
    ].copy()

    records = []

    if candidates.empty:

        return pd.DataFrame(
            columns=REPORT_COLUMNS
        )

    groups = candidates.groupby(
        fields,
        dropna=False,
        sort=False
    )

    for values, group in groups:

        group_id = generate_group_id(
            platform,
            values
        )

        for _, row in group.iterrows():

            records.append({
                "review_id": row["review_id"],
                "platform": platform,
                "product_id": row["product_id"],
                "duplicate_group_id": group_id,
                "group_size": len(group),
                "confidence": confidence,
                "recommended_action":
                    "Preserve pending investigation"
            })

    return pd.DataFrame(
        records,
        columns=REPORT_COLUMNS
    )


# 5. Repeated feedback text analysis

def analyze_repeated_feedback(data):

    records = []

    for platform in ["Amazon", "Flipkart"]:

        subset = data.loc[
            data["platform"] == platform
        ].copy()

        valid = subset.loc[
            ~detect_missing_values(
                subset["review_text"]
            )
        ]

        repeated = valid["review_text"].duplicated(
            keep=False
        )

        repeated_count = int(repeated.sum())

        records.append({
            "platform": platform,
            "total_records": len(subset),
            "records_with_review_text": len(valid),
            "repeated_text_records": repeated_count,
            "repeated_text_percentage": round(
                repeated_count / len(valid) * 100,
                2
            ) if len(valid) else 0.0,
            "action":
                "Preserve; repeated text alone is insufficient"
        })

    return pd.DataFrame(records)


# 6. Generate platform summary

def generate_duplicate_summary(data, candidates):

    records = []

    for platform in ["Amazon", "Flipkart"]:

        source = data.loc[
            data["platform"] == platform
        ]

        flagged = candidates.loc[
            candidates["platform"] == platform
        ]

        candidate_count = len(flagged)

        group_count = int(
            flagged["duplicate_group_id"].nunique()
        )

        records.append({
            "platform": platform,
            "total_records": len(source),
            "duplicate_candidate_records": candidate_count,
            "duplicate_candidate_groups": group_count,
            "candidate_records_beyond_one_per_group":
                candidate_count - group_count,
            "candidate_percentage": round(
                candidate_count / len(source) * 100,
                2
            ) if len(source) else 0.0,
            "records_removed": 0
        })

    return pd.DataFrame(records)


# 7. Complete duplicate investigation workflow

def handle_duplicates(data):

    validate_input(data)

    logger.info(
        "Duplicate feedback investigation started."
    )

    result = data.copy(deep=True)

    duplicate_ids = detect_duplicate_review_ids(
        result
    )

    if not duplicate_ids.empty:

        raise ValidationError(
            "Duplicate review IDs detected. "
            "Manual investigation required."
        )

    amazon_candidates = detect_platform_duplicates(
        result,
        "Amazon"
    )

    flipkart_candidates = detect_platform_duplicates(
        result,
        "Flipkart"
    )

    candidates = pd.concat(
        [
            amazon_candidates,
            flipkart_candidates
        ],
        ignore_index=True
    )

    repeated_feedback = analyze_repeated_feedback(
        result
    )

    platform_summary = generate_duplicate_summary(
        result,
        candidates
    )

    summary = {
        "input_records": len(data),
        "output_records": len(result),
        "total_columns": len(result.columns),
        "duplicate_review_id_records": len(
            duplicate_ids
        ),
        "amazon_candidate_records": len(
            amazon_candidates
        ),
        "flipkart_candidate_records": len(
            flipkart_candidates
        ),
        "total_candidate_records": len(
            candidates
        ),
        "total_candidate_groups": int(
            candidates[
                "duplicate_group_id"
            ].nunique()
        ),
        "records_removed": 0,
        "automatic_duplicate_deletion": False,
        "all_records_preserved": result.equals(data),
        "manual_investigation_required":
            not candidates.empty,
        "duplicate_investigation_completed": True,
        "final_transformation_completed": False
    }

    logger.info(
        "Duplicate investigation completed. "
        "Rows: %s | Candidates: %s",
        len(result),
        len(candidates)
    )

    return {
        "data": result,
        "duplicate_review_ids": duplicate_ids,
        "amazon_candidates": amazon_candidates,
        "flipkart_candidates": flipkart_candidates,
        "candidates": candidates,
        "repeated_feedback": repeated_feedback,
        "platform_summary": platform_summary,
        "summary": summary
    }
