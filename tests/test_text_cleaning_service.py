
"""
ReviewNexus AI
Text Cleaning Service Unit Tests
"""

import pandas as pd
import pytest

from services.etl.etl_config import (
    get_expected_columns
)

from services.etl.text_cleaning_service import (
    clean_text,
    calculate_text_statistics,
    handle_text_cleaning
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
            "product_id": "PRODUCT001",
            "product_name": "  Test Smartphone  ",
            "brand": " Test Brand ",
            "category": "Smartphones",
            "review_title": " Good product ",
            "review_text": "  Very   good product!  ",
            "rating": "5"
        })

        rows.append(row)

    return pd.DataFrame(
        rows,
        columns=get_expected_columns()
    ).astype("string")


# Individual text cleaning tests

@pytest.mark.parametrize(
    "original,expected",
    [
        ("  Good product  ", "Good product"),
        ("Very   good", "Very good"),
        ("Good\nproduct", "Good product"),
        ("Good\tproduct", "Good product"),
        ("Good &amp; useful", "Good & useful"),
        ("<b>Good</b>", "Good"),
        ("Good<br>product", "Good product"),
        ("Good\u200b product", "Good product"),
        ("\ufeffGood", "Good"),
        ("Cafe\u0301", "Café"),
        ("NOT GOOD!!!", "NOT GOOD!!!"),
        ("Bad product 😡", "Bad product 😡"),
        ("Battery 5000mAh", "Battery 5000mAh"),
        ("बहुत अच्छा प्रोडक्ट", "बहुत अच्छा प्रोडक्ट"),
        ("Price < 500", "Price < 500"),
        ("NA", "NA"),
        ("Don't buy", "Don't buy"),
        ("👨‍👩‍👧", "👨‍👩‍👧"),
        ("Good\x00product", "Good product"),
        ("&lt;3", "<3")
    ]
)
def test_clean_text(original, expected):

    assert clean_text(original) == expected


@pytest.mark.parametrize(
    "value",
    [None, pd.NA, "", "   ", "<br>"]
)
def test_missing_text(value):

    assert pd.isna(clean_text(value))


# Workflow tests

def test_original_data_unchanged(sample_data):

    original = sample_data.copy(deep=True)

    handle_text_cleaning(sample_data)

    pd.testing.assert_frame_equal(
        sample_data,
        original
    )


def test_no_record_removal(sample_data):

    result = handle_text_cleaning(sample_data)

    assert len(result["data"]) == len(sample_data)

    assert result["summary"]["records_removed"] == 0


def test_review_ids_preserved(sample_data):

    result = handle_text_cleaning(sample_data)

    assert result["data"]["review_id"].equals(
        sample_data["review_id"]
    )


def test_rating_preserved(sample_data):

    result = handle_text_cleaning(sample_data)

    assert result["data"]["rating"].equals(
        sample_data["rating"]
    )


def test_eight_text_columns(sample_data):

    result = handle_text_cleaning(sample_data)

    assert len(result["column_report"]) == 8


def test_fourteen_non_text_columns(sample_data):

    result = handle_text_cleaning(sample_data)

    assert result["summary"][
        "non_text_columns_preserved"
    ] == 14


def test_changed_values_detected(sample_data):

    result = handle_text_cleaning(sample_data)

    assert result["summary"][
        "total_changed_values"
    ] > 0


def test_cleaning_is_repeatable(sample_data):

    first = handle_text_cleaning(sample_data)

    second = handle_text_cleaning(first["data"])

    pd.testing.assert_frame_equal(
        first["data"],
        second["data"]
    )

    assert second["summary"][
        "total_changed_values"
    ] == 0


def test_new_missing_required_text(sample_data):

    sample_data.loc[0, "review_text"] = "<br>"

    result = handle_text_cleaning(sample_data)

    assert result["summary"][
        "newly_missing_values"
    ] == 1

    assert result["summary"][
        "required_text_missing_records"
    ] == 1


def test_platform_report(sample_data):

    result = handle_text_cleaning(sample_data)

    assert len(result["platform_report"]) == 2


def test_invalid_schema(sample_data):

    invalid = sample_data.drop(
        columns=["review_text"]
    )

    with pytest.raises(ValidationError):

        handle_text_cleaning(invalid)


def test_text_statistics():

    series = pd.Series(
        ["Good product", "Excellent", pd.NA],
        dtype="string"
    )

    result = calculate_text_statistics(series)

    assert result["available_values"] == 2
    assert result["missing_values"] == 1
    assert result["total_words"] == 3


def test_no_raw_text_in_change_report(sample_data):

    result = handle_text_cleaning(sample_data)

    assert "review_text" not in (
        result["changed_records"].columns
    )
