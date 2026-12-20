
"""
ReviewNexus AI
Dataset Validation and Data Quality Service

Day 3 - Step 3.6.5
"""

from datetime import date

import pandas as pd

from services.exceptions import (
    DatasetError,
    EmptyDataError,
    ValidationError
)


# ==========================================
# DATASET VALIDATION CONFIGURATION
# ==========================================

REQUIRED_COLUMNS = [
    "review_id",
    "platform",
    "category",
    "brand",
    "product_name",
    "review_date",
    "rating",
    "review_text"
]

SUPPORTED_PLATFORMS = [
    "Amazon",
    "Flipkart"
]


# ==========================================
# DATAFRAME VALIDATION
# ==========================================

def validate_dataframe(data):

    if not isinstance(data, pd.DataFrame):

        raise DatasetError(
            "Dataset must be a Pandas DataFrame."
        )

    if data.empty:

        raise EmptyDataError(
            "The selected dataset contains no records."
        )

    if data.columns.duplicated().any():

        raise ValidationError(
            "Dataset contains duplicate column names."
        )

    return True


# ==========================================
# REQUIRED COLUMN VALIDATION
# ==========================================

def get_missing_columns(data):

    return [
        column
        for column in REQUIRED_COLUMNS
        if column not in data.columns
    ]


# ==========================================
# MISSING VALUE DETECTION
# ==========================================

def get_missing_mask(series):

    blank_values = (
        series.astype("string")
        .str.strip()
        .eq("")
        .fillna(False)
    )

    return series.isna() | blank_values


def get_missing_values(data):

    result = {}

    for column in data.columns:

        count = int(
            get_missing_mask(data[column]).sum()
        )

        if count > 0:

            result[column] = count

    return result


# ==========================================
# DUPLICATE RECORD DETECTION
# ==========================================

def get_duplicate_count(data):

    return int(
        data.duplicated().sum()
    )


# ==========================================
# DUPLICATE REVIEW ID DETECTION
# ==========================================

def get_duplicate_review_ids(data):

    if not {
        "platform",
        "review_id"
    }.issubset(data.columns):

        return 0

    valid_ids = (
        ~get_missing_mask(data["review_id"])
        & ~get_missing_mask(data["platform"])
    )

    identity = data.loc[
        valid_ids,
        ["platform", "review_id"]
    ].copy()

    identity["platform"] = (
        identity["platform"]
        .astype("string")
        .str.strip()
        .str.casefold()
    )

    identity["review_id"] = (
        identity["review_id"]
        .astype("string")
        .str.strip()
    )

    return int(
        identity.duplicated().sum()
    )


# ==========================================
# CUSTOMER RATING VALIDATION
# ==========================================

def get_invalid_rating_count(data):

    if "rating" not in data.columns:

        return 0

    ratings = pd.to_numeric(
        data["rating"],
        errors="coerce"
    )

    invalid = (
        ratings.isna()
        | ~ratings.between(1, 5)
        | ratings.mod(1).ne(0)
    )

    return int(invalid.sum())


# ==========================================
# REVIEW DATE VALIDATION
# ==========================================

def get_invalid_date_count(data):

    if "review_date" not in data.columns:

        return 0

    dates = pd.to_datetime(
        data["review_date"].astype("string"),
        format="mixed",
        errors="coerce",
        utc=True
    )

    today = pd.Timestamp(
        date.today(),
        tz="UTC"
    )

    invalid = (
        dates.isna()
        | dates.dt.normalize().gt(today)
    )

    return int(invalid.sum())


# ==========================================
# PLATFORM VALIDATION
# ==========================================

def get_invalid_platform_count(data):

    if "platform" not in data.columns:

        return 0

    platforms = (
        data["platform"]
        .astype("string")
        .str.strip()
        .str.casefold()
    )

    allowed = [
        platform.casefold()
        for platform in SUPPORTED_PLATFORMS
    ]

    return int(
        (~platforms.isin(allowed)).sum()
    )


# ==========================================
# REVIEW TEXT VALIDATION
# ==========================================

def get_empty_review_count(data):

    if "review_text" not in data.columns:

        return 0

    return int(
        get_missing_mask(
            data["review_text"]
        ).sum()
    )


# ==========================================
# DATA QUALITY SCORE
# ==========================================

def calculate_quality_score(
    total_records,
    total_columns,
    missing_cells,
    duplicate_records,
    duplicate_ids,
    invalid_ratings,
    invalid_dates,
    invalid_platforms,
    empty_reviews,
    missing_columns
):

    if total_records == 0:

        return 0.0

    total_cells = max(
        total_records * total_columns,
        1
    )

    def quality_score(issues, total):

        return max(
            0.0,
            100 * (1 - issues / max(total, 1))
        )

    scores = {

        "schema": quality_score(
            missing_columns,
            len(REQUIRED_COLUMNS)
        ),

        "completeness": quality_score(
            missing_cells,
            total_cells
        ),

        "uniqueness": quality_score(
            max(duplicate_records, duplicate_ids),
            total_records
        ),

        "ratings": quality_score(
            invalid_ratings,
            total_records
        ),

        "dates": quality_score(
            invalid_dates,
            total_records
        ),

        "platforms": quality_score(
            invalid_platforms,
            total_records
        ),

        "review_text": quality_score(
            empty_reviews,
            total_records
        )
    }

    weights = {
        "schema": 0.20,
        "completeness": 0.20,
        "uniqueness": 0.15,
        "ratings": 0.15,
        "dates": 0.10,
        "platforms": 0.10,
        "review_text": 0.10
    }

    score = sum(
        scores[key] * weights[key]
        for key in weights
    )

    return round(
        max(0, min(100, score)),
        2
    )


# ==========================================
# QUALITY CLASSIFICATION
# ==========================================

def get_quality_status(score):

    if score >= 95:

        return "Excellent"

    if score >= 85:

        return "Good"

    if score >= 70:

        return "Needs Improvement"

    return "Poor"


# ==========================================
# COMPLETE DATASET VALIDATION
# ==========================================

def validate_dataset(data):

    validate_dataframe(data)

    total_records = len(data)

    total_columns = len(data.columns)

    missing_columns = get_missing_columns(data)

    missing_values = get_missing_values(data)

    missing_cells = sum(
        missing_values.values()
    )

    required_missing_values = {
        column: count
        for column, count in missing_values.items()
        if column in REQUIRED_COLUMNS
    }

    duplicate_records = get_duplicate_count(data)

    duplicate_ids = get_duplicate_review_ids(data)

    invalid_ratings = get_invalid_rating_count(data)

    invalid_dates = get_invalid_date_count(data)

    invalid_platforms = (
        get_invalid_platform_count(data)
    )

    empty_reviews = get_empty_review_count(data)

    errors = []

    warnings = []

    recommendations = []


    # ======================================
    # SCHEMA VALIDATION
    # ======================================

    if missing_columns:

        errors.append(
            "Required columns are missing: "
            + ", ".join(missing_columns)
        )

        recommendations.append(
            "Standardize the dataset column names."
        )


    # ======================================
    # MISSING VALUE VALIDATION
    # ======================================

    if required_missing_values:

        errors.append(
            "Required columns contain missing values."
        )

        recommendations.append(
            "Resolve missing mandatory values "
            "before loading the dataset."
        )

    optional_missing_cells = (
        missing_cells
        - sum(required_missing_values.values())
    )

    if optional_missing_cells > 0:

        warnings.append(
            f"{optional_missing_cells} missing values "
            "detected in optional columns."
        )


    # ======================================
    # DUPLICATE VALIDATION
    # ======================================

    if duplicate_records > 0:

        errors.append(
            f"{duplicate_records} duplicate rows detected."
        )

        recommendations.append(
            "Remove duplicate records after verification."
        )

    if duplicate_ids > 0:

        errors.append(
            f"{duplicate_ids} duplicate review IDs detected."
        )

        recommendations.append(
            "Ensure review IDs are unique "
            "within each platform."
        )


    # ======================================
    # RATING VALIDATION
    # ======================================

    if invalid_ratings > 0:

        errors.append(
            f"{invalid_ratings} invalid ratings detected."
        )

        recommendations.append(
            "Keep only valid whole-number ratings "
            "between 1 and 5."
        )


    # ======================================
    # DATE VALIDATION
    # ======================================

    if invalid_dates > 0:

        errors.append(
            f"{invalid_dates} invalid review dates detected."
        )

        recommendations.append(
            "Standardize dates and investigate "
            "invalid or future review dates."
        )


    # ======================================
    # PLATFORM VALIDATION
    # ======================================

    if invalid_platforms > 0:

        errors.append(
            f"{invalid_platforms} unsupported "
            "platform values detected."
        )

        recommendations.append(
            "Use Amazon or Flipkart as platform names."
        )


    # ======================================
    # REVIEW TEXT VALIDATION
    # ======================================

    if empty_reviews > 0:

        errors.append(
            f"{empty_reviews} empty review texts detected."
        )

        recommendations.append(
            "Separate reviews without customer text "
            "from text-based sentiment analysis."
        )


    # ======================================
    # CALCULATE DATA QUALITY
    # ======================================

    score = calculate_quality_score(
        total_records=total_records,
        total_columns=total_columns,
        missing_cells=missing_cells,
        duplicate_records=duplicate_records,
        duplicate_ids=duplicate_ids,
        invalid_ratings=invalid_ratings,
        invalid_dates=invalid_dates,
        invalid_platforms=invalid_platforms,
        empty_reviews=empty_reviews,
        missing_columns=len(missing_columns)
    )

    return {

        "is_valid": len(errors) == 0,

        "total_records": total_records,

        "total_columns": total_columns,

        "missing_columns": missing_columns,

        "missing_values": missing_values,

        "missing_cells": missing_cells,

        "duplicate_records": duplicate_records,

        "duplicate_review_ids": duplicate_ids,

        "invalid_ratings": invalid_ratings,

        "invalid_dates": invalid_dates,

        "invalid_platforms": invalid_platforms,

        "empty_reviews": empty_reviews,

        "quality_score": score,

        "quality_status": get_quality_status(score),

        "errors": errors,

        "warnings": warnings,

        "recommendations": recommendations
    }


# ==========================================
# STRICT DATASET VALIDATION
# ==========================================

def require_valid_dataset(data):

    report = validate_dataset(data)

    if not report["is_valid"]:

        raise ValidationError(
            "Dataset failed validation. "
            "Review the data quality report."
        )

    return report
