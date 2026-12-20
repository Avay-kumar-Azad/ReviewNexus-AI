
"""
ReviewNexus AI
Data Quality Control Unit Tests
"""

import pandas as pd
import pytest

from services.etl.etl_config import (
    get_expected_columns
)

from services.etl.quality_control_service import (
    missing_mask,
    validate_input,
    get_rejection_rules,
    handle_quality_control
)

from services.exceptions import ValidationError

@pytest.fixture
def sample_data():

    rows = []

    for i, platform in enumerate(
        ["Amazon", "Flipkart"]
    ):

        row = {
            column: pd.NA
            for column in get_expected_columns()
        }

        row.update({
            "review_id": f"TEST{i + 1}",
            "platform": platform,
            "product_id": f"PRODUCT{i + 1}",
            "product_name": "Test Smartphone",
            "brand": "Samsung",
            "category": "Smartphones",
            "review_text": "Good product",
            "rating": 5,
            "product_price": 12999.50
        })

        if platform == "Amazon":

            row.update({
                "review_date": "2023-11-14",
                "review_timestamp": 1700000000000
            })

        rows.append(row)

    return pd.DataFrame(
        rows,
        columns=get_expected_columns()
    )

def test_missing_detection():

    series = pd.Series(
        [None, "", " ", "Valid"]
    )

    assert missing_mask(series).sum() == 3

def test_valid_input(sample_data):

    assert validate_input(sample_data)

def test_invalid_schema(sample_data):

    with pytest.raises(ValidationError):

        validate_input(
            sample_data.drop(columns=["rating"])
        )

def test_empty_input(sample_data):

    with pytest.raises(ValidationError):

        validate_input(sample_data.iloc[0:0])

def test_missing_review_id(sample_data):

    sample_data.loc[0, "review_id"] = pd.NA

    with pytest.raises(ValidationError):

        handle_quality_control(sample_data)

def test_duplicate_review_id(sample_data):

    sample_data.loc[1, "review_id"] = "TEST1"

    with pytest.raises(ValidationError):

        handle_quality_control(sample_data)

def test_invalid_platform(sample_data):

    sample_data.loc[0, "platform"] = "Unknown"

    with pytest.raises(ValidationError):

        handle_quality_control(sample_data)

@pytest.mark.parametrize(
    "column",
    [
        "product_id",
        "product_name",
        "review_text"
    ]
)
def test_missing_required_field(
    sample_data,
    column
):

    sample_data.loc[0, column] = pd.NA

    result = handle_quality_control(sample_data)

    assert len(result["rejected_data"]) == 1

@pytest.mark.parametrize(
    "rating",
    [0, 6, 3.5, pd.NA]
)
def test_invalid_rating(sample_data, rating):

    sample_data["rating"] = (
        sample_data["rating"].astype("object")
    )

    sample_data.loc[0, "rating"] = rating

    result = handle_quality_control(sample_data)

    assert len(result["rejected_data"]) == 1

def test_invalid_category(sample_data):

    sample_data.loc[0, "category"] = "Invalid"

    result = handle_quality_control(sample_data)

    assert len(result["rejected_data"]) == 1

def test_missing_brand_warning(sample_data):

    sample_data.loc[0, "brand"] = pd.NA

    result = handle_quality_control(sample_data)

    assert len(result["accepted_data"]) == 2

    assert "MISSING_BRAND" in (
        result["warning_issues"]["reason"].tolist()
    )

def test_flipkart_missing_date(sample_data):

    result = handle_quality_control(sample_data)

    assert len(result["accepted_data"]) == 2

    assert result["warning_issues"].empty

def test_missing_optional_price(sample_data):

    sample_data.loc[0, "product_price"] = pd.NA

    result = handle_quality_control(sample_data)

    assert len(result["accepted_data"]) == 2

def test_unclassified_category(sample_data):

    sample_data.loc[0, "category"] = "Unclassified"

    result = handle_quality_control(sample_data)

    assert len(result["accepted_data"]) == 2

    assert "UNCLASSIFIED_CATEGORY" in (
        result["warning_issues"]["reason"].tolist()
    )

def test_date_timestamp_conflict(sample_data):

    sample_data.loc[0, "review_date"] = "2023-11-15"

    result = handle_quality_control(sample_data)

    assert "DATE_TIMESTAMP_CONFLICT" in (
        result["warning_issues"]["reason"].tolist()
    )

def test_all_records_accepted(sample_data):

    result = handle_quality_control(sample_data)

    assert len(result["accepted_data"]) == 2

    assert result["rejected_data"].empty

def test_multiple_rejection_reasons(sample_data):

    sample_data.loc[0, "review_text"] = pd.NA
    sample_data.loc[0, "product_name"] = pd.NA

    result = handle_quality_control(sample_data)

    assert len(result["rejected_data"]) == 1
    assert len(result["rejection_issues"]) == 2

def test_record_reconciliation(sample_data):

    sample_data.loc[0, "review_text"] = pd.NA

    result = handle_quality_control(sample_data)

    assert (
        len(result["accepted_data"])
        + len(result["rejected_data"])
        == len(sample_data)
    )

def test_no_overlap(sample_data):

    sample_data.loc[0, "review_text"] = pd.NA

    result = handle_quality_control(sample_data)

    accepted = set(
        result["accepted_data"]["review_id"]
    )

    rejected = set(
        result["rejected_data"]["review_id"]
    )

    assert not accepted.intersection(rejected)

def test_original_data_unchanged(sample_data):

    original = sample_data.copy(deep=True)

    handle_quality_control(sample_data)

    pd.testing.assert_frame_equal(
        original,
        sample_data
    )

def test_accepted_schema(sample_data):

    result = handle_quality_control(sample_data)

    assert (
        result["accepted_data"].columns.tolist()
        == get_expected_columns()
    )

def test_rejected_schema(sample_data):

    result = handle_quality_control(sample_data)

    assert len(
        result["rejected_data"].columns
    ) == 24

def test_quality_score_range(sample_data):

    result = handle_quality_control(sample_data)

    score = result["summary"]["data_quality_score"]

    assert 0 <= score <= 100

def test_perfect_structural_quality(sample_data):

    result = handle_quality_control(sample_data)

    assert result["summary"][
        "data_quality_score"
    ] == 100

def test_platform_reconciliation(sample_data):

    result = handle_quality_control(sample_data)

    report = result["platform_summary"]

    assert report["input_records"].sum() == 2

    assert (
        report["accepted_records"].sum()
        + report["rejected_records"].sum()
        == 2
    )

def test_flipkart_completeness_columns(sample_data):

    result = handle_quality_control(sample_data)

    report = result["completeness"]

    flipkart = report.loc[
        report["platform"] == "Flipkart"
    ]

    assert flipkart.iloc[0]["evaluated_columns"] == 10

def test_no_permanent_deletion(sample_data):

    result = handle_quality_control(sample_data)

    assert result["summary"][
        "permanently_deleted_records"
    ] == 0

def test_all_records_rejected(sample_data):

    sample_data["review_text"] = pd.NA

    result = handle_quality_control(sample_data)

    assert result["accepted_data"].empty
    assert len(result["rejected_data"]) == 2

def test_rejection_reasons_preserved(sample_data):

    sample_data.loc[0, "review_text"] = pd.NA

    result = handle_quality_control(sample_data)

    assert "MISSING_REVIEW_TEXT" in (
        result["rejected_data"]
        .iloc[0]["rejection_reasons"]
    )

def test_rejected_status(sample_data):

    sample_data.loc[0, "product_id"] = pd.NA

    result = handle_quality_control(sample_data)

    assert (
        result["rejected_data"]
        .iloc[0]["rejection_status"]
        == "Quarantined"
    )