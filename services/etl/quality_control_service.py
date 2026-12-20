
"""
ReviewNexus AI
Day 5 - Rejected Record Management
and Data Quality Control
"""

import pandas as pd

from services.etl.etl_config import (
    get_expected_columns,
    get_supported_categories,
    load_etl_config
)

from services.exceptions import ValidationError
from services.logger_service import get_logger


logger = get_logger("ETL.QualityControl")


REQUIRED_TEXT_FIELDS = [
    "product_id",
    "product_name",
    "review_text"
]

SUPPORTED_PLATFORMS = [
    "Amazon",
    "Flipkart"
]


# 1. Missing value detection

def missing_mask(series):

    return (
        series.isna()
        | series.astype("string")
        .str.strip()
        .eq("")
        .fillna(False)
    )


# 2. Critical dataset integrity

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
            "Invalid quality control schema."
        )

    if missing_mask(data["review_id"]).any():
        raise ValidationError(
            "Missing review IDs detected."
        )

    if data["review_id"].duplicated().any():
        raise ValidationError(
            "Duplicate review IDs detected."
        )

    if not data["platform"].isin(
        SUPPORTED_PLATFORMS
    ).all():
        raise ValidationError(
            "Unsupported platform detected."
        )

    return True


# 3. Create rejection rules

def get_rejection_rules(data):

    rules = {}

    for column in REQUIRED_TEXT_FIELDS:

        rules[f"MISSING_{column.upper()}"] = (
            missing_mask(data[column])
        )

    rating = pd.to_numeric(
        data["rating"],
        errors="coerce"
    )

    rules["INVALID_RATING"] = (
        ~rating.isin([1, 2, 3, 4, 5])
    )

    rules["INVALID_CATEGORY"] = (
        ~data["category"].isin(
            get_supported_categories()
        )
    )

    return rules


# 4. Create warning rules

def get_warning_rules(data):

    rules = {
        "MISSING_BRAND": missing_mask(
            data["brand"]
        ),

        "UNCLASSIFIED_CATEGORY": (
            data["category"]
            .eq("Unclassified")
            .fillna(False)
        ),

        "AMAZON_MISSING_REVIEW_DATE": (
            data["platform"].eq("Amazon")
            & data["review_date"].isna()
        )
    }

    dates = pd.to_datetime(
        data["review_date"],
        errors="coerce",
        utc=True
    ).dt.normalize()

    timestamps = pd.to_datetime(
        pd.to_numeric(
            data["review_timestamp"],
            errors="coerce"
        ),
        unit="ms",
        errors="coerce",
        utc=True
    ).dt.normalize()

    comparable = (
        dates.notna()
        & timestamps.notna()
    )

    rules["DATE_TIMESTAMP_CONFLICT"] = (
        comparable
        & dates.ne(timestamps)
    )

    return rules


# 5. Generate record-level issue report

def build_issue_report(
    data,
    rules,
    severity
):

    reports = []

    for reason, mask in rules.items():

        affected = data.loc[
            mask.fillna(False),
            ["review_id", "platform", "product_id"]
        ].copy()

        affected["reason"] = reason
        affected["severity"] = severity

        affected["action"] = (
            "Quarantine"
            if severity == "Rejected"
            else "Manual review"
        )

        reports.append(affected)

    return pd.concat(
        reports,
        ignore_index=True
    )


# 6. Calculate completeness

def calculate_completeness(data):

    config = load_etl_config()

    unavailable = config[
        "flipkart_unavailable_fields"
    ]

    reports = []

    for platform in SUPPORTED_PLATFORMS:

        subset = data.loc[
            data["platform"] == platform
        ]

        columns = [
            column
            for column in data.columns
            if not (
                platform == "Flipkart"
                and column in unavailable
            )
        ]

        total_cells = (
            len(subset) * len(columns)
        )

        missing_cells = sum(
            int(missing_mask(subset[c]).sum())
            for c in columns
        )

        completeness = (
            round(
                (total_cells - missing_cells)
                / total_cells * 100,
                2
            )
            if total_cells
            else None
        )

        reports.append({
            "platform": platform,
            "total_records": len(subset),
            "evaluated_columns": len(columns),
            "total_cells": total_cells,
            "missing_cells": missing_cells,
            "completeness_percentage": completeness
        })

    return pd.DataFrame(reports)


# 7. Calculate quality metrics

def calculate_quality_metrics(
    data,
    accepted,
    warnings
):

    required_fields = [
        "review_id",
        "platform",
        "product_id",
        "product_name",
        "category",
        "review_text",
        "rating"
    ]

    total_required_cells = (
        len(data) * len(required_fields)
    )

    missing_required_cells = sum(
        int(missing_mask(data[c]).sum())
        for c in required_fields
    )

    required_completeness = (
        (total_required_cells - missing_required_cells)
        / total_required_cells * 100
    )

    valid_rating_percentage = (
        pd.to_numeric(
            data["rating"],
            errors="coerce"
        ).isin([1, 2, 3, 4, 5]).mean()
        * 100
    )

    valid_category_percentage = (
        data["category"].isin(
            get_supported_categories()
        ).mean() * 100
    )

    unique_id_percentage = (
        data["review_id"].nunique()
        / len(data) * 100
    )

    acceptance_percentage = (
        len(accepted) / len(data) * 100
    )

    metrics = [
        (
            "Required field completeness",
            required_completeness,
            0.30
        ),
        (
            "Rating validity",
            valid_rating_percentage,
            0.25
        ),
        (
            "Category validity",
            valid_category_percentage,
            0.15
        ),
        (
            "Review ID uniqueness",
            unique_id_percentage,
            0.15
        ),
        (
            "Record acceptance",
            acceptance_percentage,
            0.15
        )
    ]

    report = pd.DataFrame(
        metrics,
        columns=[
            "metric",
            "percentage",
            "weight"
        ]
    )

    report["weighted_score"] = (
        report["percentage"]
        * report["weight"]
    )

    score = round(
        float(report["weighted_score"].sum()),
        2
    )

    report["percentage"] = (
        report["percentage"].round(2)
    )

    report["weighted_score"] = (
        report["weighted_score"].round(2)
    )

    if score >= 95:
        status = "Excellent"
    elif score >= 85:
        status = "Good"
    elif score >= 70:
        status = "Needs Improvement"
    else:
        status = "Poor"

    return report, score, status


# 8. Complete quality control workflow

def handle_quality_control(data):

    validate_input(data)

    logger.info(
        "Final data quality control started."
    )

    rejection_rules = get_rejection_rules(data)

    warning_rules = get_warning_rules(data)

    rejection_issues = build_issue_report(
        data,
        rejection_rules,
        "Rejected"
    )

    warning_issues = build_issue_report(
        data,
        warning_rules,
        "Warning"
    )

    rejected_ids = set(
        rejection_issues["review_id"]
    )

    rejection_mask = data["review_id"].isin(
        rejected_ids
    )

    accepted = data.loc[
        ~rejection_mask
    ].copy()

    rejected = data.loc[
        rejection_mask
    ].copy()

    # Multiple rejection reasons can belong
    # to a single review.

    reason_lookup = (
        rejection_issues.groupby("review_id")[
            "reason"
        ]
        .agg(lambda values: " | ".join(
            sorted(set(values))
        ))
    )

    rejected["rejection_reasons"] = (
        rejected["review_id"].map(reason_lookup)
    )

    rejected["rejection_status"] = (
        "Quarantined"
    )

    # Only accepted records are counted
    # in the accepted warning report.

    accepted_warnings = warning_issues.loc[
        warning_issues["review_id"].isin(
            accepted["review_id"]
        )
    ].copy()

    # Record reconciliation.

    accepted_ids = set(
        accepted["review_id"]
    )

    original_ids = set(
        data["review_id"]
    )

    reconciliation_passed = (
        len(data) == len(accepted) + len(rejected)
        and not accepted_ids.intersection(rejected_ids)
        and accepted_ids.union(rejected_ids)
        == original_ids
    )

    if not reconciliation_passed:

        raise ValidationError(
            "Record reconciliation failed."
        )

    # Platform-wise acceptance summary.

    platform_reports = []

    for platform in SUPPORTED_PLATFORMS:

        total = int(
            data["platform"].eq(platform).sum()
        )

        accepted_count = int(
            accepted["platform"].eq(platform).sum()
        )

        rejected_count = int(
            rejected["platform"].eq(platform).sum()
        )

        platform_reports.append({
            "platform": platform,
            "input_records": total,
            "accepted_records": accepted_count,
            "rejected_records": rejected_count,
            "acceptance_percentage": (
                round(accepted_count / total * 100, 2)
                if total
                else None
            )
        })

    platform_summary = pd.DataFrame(
        platform_reports
    )

    rejection_summary = (
        rejection_issues.groupby("reason")
        .size()
        .reset_index(name="affected_records")
    )

    warning_summary = (
        accepted_warnings.groupby("reason")
        .size()
        .reset_index(name="affected_records")
    )

    completeness = calculate_completeness(
        accepted
    )

    quality_metrics, score, status = (
        calculate_quality_metrics(
            data,
            accepted,
            accepted_warnings
        )
    )

    summary = {
        "input_records": len(data),
        "accepted_records": len(accepted),
        "rejected_records": len(rejected),
        "acceptance_percentage": round(
            len(accepted) / len(data) * 100,
            2
        ),
        "rejection_percentage": round(
            len(rejected) / len(data) * 100,
            2
        ),
        "total_rejection_issues": len(
            rejection_issues
        ),
        "accepted_warning_issues": len(
            accepted_warnings
        ),
        "accepted_records_with_warnings": int(
            accepted_warnings["review_id"].nunique()
        ),
        "data_quality_score": score,
        "data_quality_status": status,
        "accepted_columns": len(accepted.columns),
        "rejected_columns": len(rejected.columns),
        "record_reconciliation_passed": True,
        "unexplained_record_loss": 0,
        "permanently_deleted_records": 0,
        "quality_control_completed": True,
        "final_dataset_generated": False,
        "database_loading_completed": False
    }

    logger.info(
        "Quality control completed. "
        "Accepted: %s | Rejected: %s",
        len(accepted),
        len(rejected)
    )

    return {
        "accepted_data": accepted,
        "rejected_data": rejected,
        "rejection_issues": rejection_issues,
        "warning_issues": accepted_warnings,
        "rejection_summary": rejection_summary,
        "warning_summary": warning_summary,
        "platform_summary": platform_summary,
        "completeness": completeness,
        "quality_metrics": quality_metrics,
        "summary": summary
    }
