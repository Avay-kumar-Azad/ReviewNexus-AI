
"""
ReviewNexus AI
Day 5 - Rating, Date and Numeric Data Validation
"""

import re
from decimal import Decimal, InvalidOperation

import numpy as np
import pandas as pd

from services.etl.etl_config import (
    get_expected_columns
)

from services.exceptions import ValidationError
from services.logger_service import get_logger


logger = get_logger("ETL.TypeValidation")


TYPE_COLUMNS = [
    "rating",
    "review_date",
    "review_timestamp",
    "helpful_votes",
    "verified_purchase",
    "product_price",
    "product_average_rating",
    "product_rating_count",
    "metadata_matched"
]

BIGINT_MAX = 9223372036854775807
INTEGER_MAX = 2147483647

TRUE_VALUES = {"true", "1", "1.0", "yes"}
FALSE_VALUES = {"false", "0", "0.0", "no"}

DATE_PATTERN = re.compile(
    r"^\d{4}-\d{2}-\d{2}$"
)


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
            "Invalid type validation schema."
        )

    return True


# 2. Missing value detection

def is_missing(value):

    return (
        pd.isna(value)
        or str(value).strip() == ""
    )


# 3. Safe decimal parsing

def parse_decimal(value):

    if is_missing(value):
        return None

    try:

        number = Decimal(
            str(value).strip()
        )

        if not number.is_finite():
            return None

        return number

    except (
        InvalidOperation,
        ValueError,
        TypeError
    ):

        return None


# 4. Integer validation

def parse_integer(
    value,
    minimum=0,
    maximum=BIGINT_MAX
):

    number = parse_decimal(value)

    if number is None:
        return pd.NA

    if number < minimum or number > maximum:
        return pd.NA

    if number != number.to_integral_value():
        return pd.NA

    return int(number)


# 5. Rating validation

def parse_rating(value):

    return parse_integer(
        value,
        minimum=1,
        maximum=5
    )


# 6. Numeric validation

def parse_numeric(
    value,
    minimum=0,
    maximum=None
):

    number = parse_decimal(value)

    if number is None:
        return pd.NA

    if number < minimum:
        return pd.NA

    if maximum is not None and number > maximum:
        return pd.NA

    try:

        result = float(number)

    except (OverflowError, ValueError):

        return pd.NA

    if not np.isfinite(result):
        return pd.NA

    return result


# 7. Boolean validation

def parse_boolean(value):

    if is_missing(value):
        return pd.NA

    text = str(value).strip().lower()

    if text in TRUE_VALUES:
        return True

    if text in FALSE_VALUES:
        return False

    return pd.NA


# 8. Date validation

def parse_date(value):

    if is_missing(value):
        return pd.NaT

    if isinstance(value, pd.Timestamp):

        text = value.strftime("%Y-%m-%d")

    else:

        text = str(value).strip()

    # Source dates must use ISO format.
    # Avoid ambiguous day/month interpretation.

    if not DATE_PATTERN.fullmatch(text):
        return pd.NaT

    date = pd.to_datetime(
        text,
        format="%Y-%m-%d",
        errors="coerce"
    )

    if pd.isna(date):
        return pd.NaT

    today = (
        pd.Timestamp.now(tz="UTC")
        .normalize()
        .tz_localize(None)
    )

    if date > today:
        return pd.NaT

    return date


# 9. Unix millisecond timestamp validation

def parse_timestamp(value):

    number = parse_integer(
        value,
        minimum=0,
        maximum=BIGINT_MAX
    )

    if pd.isna(number):
        return pd.NA

    timestamp = pd.to_datetime(
        number,
        unit="ms",
        utc=True,
        errors="coerce"
    )

    if pd.isna(timestamp):
        return pd.NA

    if timestamp > pd.Timestamp.now(tz="UTC"):
        return pd.NA

    return number


# 10. Column-specific validation rules

VALIDATION_RULES = {
    "rating": (
        parse_rating,
        "Int64"
    ),

    "review_date": (
        parse_date,
        "datetime64[ns]"
    ),

    "review_timestamp": (
        parse_timestamp,
        "Int64"
    ),

    "helpful_votes": (
        lambda value: parse_integer(
            value,
            maximum=INTEGER_MAX
        ),
        "Int64"
    ),

    "verified_purchase": (
        parse_boolean,
        "boolean"
    ),

    "product_price": (
        lambda value: parse_numeric(
            value,
            minimum=0,
            maximum=Decimal("999999999999.99")
        ),
        "Float64"
    ),

    "product_average_rating": (
        lambda value: parse_numeric(
            value,
            minimum=1,
            maximum=5
        ),
        "Float64"
    ),

    "product_rating_count": (
        parse_integer,
        "Int64"
    ),

    "metadata_matched": (
        parse_boolean,
        "boolean"
    )
}


# 11. Complete type validation workflow

def handle_type_validation(data):

    validate_input(data)

    logger.info(
        "Data type validation started."
    )

    result = data.copy(deep=True)

    column_reports = []
    issue_reports = []

    for column in TYPE_COLUMNS:

        parser, target_dtype = (
            VALIDATION_RULES[column]
        )

        before = data[column]

        missing_before = before.map(
            is_missing
        ).astype(bool)

        after = before.map(
            parser
        ).astype(target_dtype)

        invalid = (
            ~missing_before
            & after.isna()
        )

        column_reports.append({
            "column": column,
            "original_dtype": str(before.dtype),
            "target_dtype": target_dtype,
            "actual_dtype": str(after.dtype),
            "total_records": len(data),
            "missing_before": int(
                missing_before.sum()
            ),
            "valid_values": int(
                after.notna().sum()
            ),
            "invalid_values": int(
                invalid.sum()
            ),
            "missing_after": int(
                after.isna().sum()
            )
        })

        affected = data.loc[
            invalid,
            ["review_id", "platform"]
        ].copy()

        affected["column"] = column

        affected["issue"] = (
            "Invalid value or out of range"
        )

        affected["severity"] = (
            "Required"
            if column == "rating"
            else "Optional"
        )

        affected["action"] = (
            "Flag for rejection review"
            if column == "rating"
            else "Converted to NULL"
        )

        issue_reports.append(affected)

        result[column] = after

    column_report = pd.DataFrame(
        column_reports
    )

    issues = pd.concat(
        issue_reports,
        ignore_index=True
    )

    # Missing or invalid required ratings.

    required_issues = result.loc[
        result["rating"].isna(),
        ["review_id", "platform"]
    ].copy()

    required_issues["column"] = "rating"

    required_issues["reason"] = (
        "Missing or invalid required rating"
    )

    # Check date and timestamp consistency.
    # Only compare rows where both values exist.

    comparable = (
        result["review_date"].notna()
        & result["review_timestamp"].notna()
    )

    date_subset = result.loc[comparable]

    timestamp_dates = pd.to_datetime(
        date_subset["review_timestamp"],
        unit="ms",
        utc=True,
        errors="coerce"
    ).dt.tz_localize(None).dt.normalize()

    mismatch = (
        timestamp_dates
        != date_subset["review_date"]
    )

    date_conflicts = date_subset.loc[
        mismatch,
        ["review_id", "platform"]
    ].copy()

    date_conflicts["issue"] = (
        "Review date differs from UTC timestamp date"
    )

    date_conflicts["action"] = (
        "Investigate before database loading"
    )

    # Platform-wise validation statistics.

    platform_reports = []

    for platform in ["Amazon", "Flipkart"]:

        mask = result["platform"].eq(
            platform
        ).fillna(False)

        subset = result.loc[mask]

        platform_issues = issues.loc[
            issues["platform"] == platform
        ]

        platform_reports.append({
            "platform": platform,
            "total_records": len(subset),
            "valid_ratings": int(
                subset["rating"].notna().sum()
            ),
            "missing_or_invalid_ratings": int(
                subset["rating"].isna().sum()
            ),
            "available_review_dates": int(
                subset["review_date"].notna().sum()
            ),
            "available_prices": int(
                subset["product_price"].notna().sum()
            ),
            "invalid_value_issues": len(
                platform_issues
            ),
            "average_rating": (
                round(
                    float(subset["rating"].mean()),
                    2
                )
                if subset["rating"].notna().any()
                else None
            )
        })

    platform_report = pd.DataFrame(
        platform_reports
    )

    # Preserve all other source columns.

    untouched = [
        column
        for column in data.columns
        if column not in TYPE_COLUMNS
    ]

    if not result[untouched].equals(
        data[untouched]
    ):

        raise ValidationError(
            "Unrelated columns were modified."
        )

    if len(result) != len(data):

        raise ValidationError(
            "Unexpected record loss detected."
        )

    summary = {
        "input_records": len(data),
        "output_records": len(result),
        "total_columns": len(result.columns),
        "validated_columns": len(TYPE_COLUMNS),
        "untouched_columns": len(untouched),
        "total_invalid_values": len(issues),
        "invalid_required_values": int(
            issues["severity"].eq("Required").sum()
        ),
        "invalid_optional_values": int(
            issues["severity"].eq("Optional").sum()
        ),
        "required_rating_issue_records": len(
            required_issues
        ),
        "date_timestamp_conflicts": len(
            date_conflicts
        ),
        "records_removed": 0,
        "fabricated_values": 0,
        "review_ids_preserved": True,
        "untouched_columns_preserved": True,
        "type_validation_completed": True,
        "final_transformation_completed": False
    }

    logger.info(
        "Type validation completed. "
        "Rows: %s | Invalid values: %s",
        len(result),
        len(issues)
    )

    return {
        "data": result,
        "column_report": column_report,
        "issues": issues,
        "required_issues": required_issues,
        "date_conflicts": date_conflicts,
        "platform_report": platform_report,
        "summary": summary
    }
