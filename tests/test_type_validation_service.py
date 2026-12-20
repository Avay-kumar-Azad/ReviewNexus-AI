
"""
ReviewNexus AI
Data Type Validation Unit Tests
"""

import pandas as pd
import pytest

from services.etl.etl_config import (
    get_expected_columns
)

from services.etl.type_validation_service import (
    parse_rating,
    parse_integer,
    parse_numeric,
    parse_boolean,
    parse_date,
    parse_timestamp,
    handle_type_validation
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
            "product_name": "Test Smartphone",
            "brand": "Test Brand",
            "category": "Smartphones",
            "review_text": "Good product",
            "rating": "5",
            "product_price": "12999.50"
        })

        if platform == "Amazon":

            row.update({
                "review_date": "2023-11-14",
                "review_timestamp": "1700000000000",
                "helpful_votes": "10",
                "verified_purchase": "true",
                "product_average_rating": "4.5",
                "product_rating_count": "100",
                "metadata_matched": "true"
            })

        rows.append(row)

    return pd.DataFrame(
        rows,
        columns=get_expected_columns()
    ).astype("string")


@pytest.mark.parametrize(
    "value,expected",
    [
        ("1", 1),
        ("3", 3),
        ("5", 5),
        ("5.0", 5)
    ]
)
def test_valid_rating(value, expected):

    assert parse_rating(value) == expected


@pytest.mark.parametrize(
    "value",
    ["0", "6", "3.5", "-1", "abc", None]
)
def test_invalid_rating(value):

    assert pd.isna(parse_rating(value))


@pytest.mark.parametrize(
    "value",
    ["-1", "2.5", "abc", "Infinity"]
)
def test_invalid_integer(value):

    assert pd.isna(parse_integer(value))


def test_valid_integer():

    assert parse_integer("100") == 100


def test_bigint_overflow():

    assert pd.isna(
        parse_integer("9223372036854775808")
    )


def test_valid_numeric():

    assert parse_numeric("12999.50") == 12999.50


@pytest.mark.parametrize(
    "value",
    ["-500", "NaN", "Infinity", "abc"]
)
def test_invalid_numeric(value):

    assert pd.isna(parse_numeric(value))


@pytest.mark.parametrize(
    "value,expected",
    [
        ("true", True),
        ("false", False),
        ("1", True),
        ("0", False),
        ("YES", True),
        ("NO", False)
    ]
)
def test_boolean(value, expected):

    assert parse_boolean(value) is expected


def test_invalid_boolean():

    assert pd.isna(
        parse_boolean("unknown")
    )


def test_valid_date():

    assert parse_date(
        "2023-08-15"
    ) == pd.Timestamp("2023-08-15")


@pytest.mark.parametrize(
    "value",
    [
        "2023-02-30",
        "15/08/2023",
        "abc",
        "2999-01-01"
    ]
)
def test_invalid_date(value):

    assert pd.isna(parse_date(value))


def test_valid_timestamp():

    assert parse_timestamp(
        "1700000000000"
    ) == 1700000000000


def test_invalid_timestamp():

    assert pd.isna(
        parse_timestamp("-1")
    )


def test_output_data_types(sample_data):

    result = handle_type_validation(
        sample_data
    )["data"]

    assert str(result["rating"].dtype) == "Int64"
    assert str(result["product_price"].dtype) == "Float64"
    assert str(result["verified_purchase"].dtype) == "boolean"
    assert str(result["review_date"].dtype) == "datetime64[ns]"


def test_original_data_unchanged(sample_data):

    original = sample_data.copy(deep=True)

    handle_type_validation(sample_data)

    pd.testing.assert_frame_equal(
        sample_data,
        original
    )


def test_no_record_removal(sample_data):

    result = handle_type_validation(sample_data)

    assert len(result["data"]) == len(sample_data)

    assert result["summary"]["records_removed"] == 0


def test_invalid_required_rating(sample_data):

    sample_data.loc[0, "rating"] = "9"

    result = handle_type_validation(sample_data)

    assert result["summary"][
        "required_rating_issue_records"
    ] == 1


def test_invalid_optional_price(sample_data):

    sample_data.loc[0, "product_price"] = "-500"

    result = handle_type_validation(sample_data)

    assert pd.isna(
        result["data"].loc[0, "product_price"]
    )

    assert result["summary"][
        "invalid_optional_values"
    ] == 1


def test_flipkart_date_preserved(sample_data):

    result = handle_type_validation(sample_data)

    assert pd.isna(
        result["data"].loc[1, "review_date"]
    )


def test_date_timestamp_consistency(sample_data):

    result = handle_type_validation(sample_data)

    assert result["date_conflicts"].empty


def test_date_timestamp_conflict(sample_data):

    sample_data.loc[0, "review_date"] = "2023-11-15"

    result = handle_type_validation(sample_data)

    assert len(result["date_conflicts"]) == 1


def test_nine_validated_columns(sample_data):

    result = handle_type_validation(sample_data)

    assert len(result["column_report"]) == 9


def test_thirteen_untouched_columns(sample_data):

    result = handle_type_validation(sample_data)

    assert result["summary"][
        "untouched_columns"
    ] == 13


def test_review_ids_preserved(sample_data):

    result = handle_type_validation(sample_data)

    assert result["data"]["review_id"].equals(
        sample_data["review_id"]
    )


def test_invalid_schema(sample_data):

    invalid = sample_data.drop(
        columns=["rating"]
    )

    with pytest.raises(ValidationError):

        handle_type_validation(invalid)
