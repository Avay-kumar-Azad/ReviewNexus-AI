
"""
ReviewNexus AI
Missing Value Service Unit Tests
"""

import pandas as pd
import pytest

from services.etl.etl_config import (
    get_expected_columns,
    load_etl_config
)

from services.etl.missing_value_service import (
    detect_missing_values,
    normalize_missing_values,
    classify_missing_field,
    analyze_missing_values,
    handle_missing_values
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
            "brand": "Test Brand",
            "category": "Smartphones",
            "review_text": "Good product",
            "rating": "5"
        })

        rows.append(row)

    return pd.DataFrame(
        rows,
        columns=get_expected_columns()
    )


def test_detect_missing_values():

    series = pd.Series([
        None, "", " ", pd.NA, "Good", "0"
    ])

    assert detect_missing_values(
        series
    ).sum() == 4


def test_normalize_blank_values(sample_data):

    sample_data.loc[0, "brand"] = "   "

    result = normalize_missing_values(
        sample_data
    )

    assert pd.isna(result.loc[0, "brand"])


def test_original_data_unchanged(sample_data):

    original = sample_data.copy(deep=True)

    handle_missing_values(sample_data)

    pd.testing.assert_frame_equal(
        sample_data,
        original
    )


def test_preserve_literal_text(sample_data):

    sample_data.loc[0, "review_text"] = "NA"

    result = normalize_missing_values(
        sample_data
    )

    assert result.loc[0, "review_text"] == "NA"


def test_critical_classification():

    assert classify_missing_field(
        "Amazon", "review_id"
    ) == "Critical"


def test_required_classification():

    assert classify_missing_field(
        "Amazon", "rating"
    ) == "Required"


def test_recoverable_classification():

    assert classify_missing_field(
        "Amazon", "brand"
    ) == "Recoverable"


def test_expected_unavailable_classification():

    assert classify_missing_field(
        "Flipkart", "review_date"
    ) == "Expected Unavailable"


def test_optional_classification():

    assert classify_missing_field(
        "Amazon", "product_price"
    ) == "Optional"


def test_analysis_report_size(sample_data):

    result = analyze_missing_values(
        sample_data
    )

    assert len(result) == 44


def test_missing_rating_flagged(sample_data):

    sample_data.loc[0, "rating"] = pd.NA

    result = handle_missing_values(
        sample_data
    )

    assert result["summary"][
        "rejection_candidate_records"
    ] == 1


def test_missing_brand_recoverable(sample_data):

    sample_data.loc[0, "brand"] = pd.NA

    result = handle_missing_values(
        sample_data
    )

    assert result["summary"][
        "recoverable_records"
    ] == 1


def test_missing_critical_id(sample_data):

    sample_data.loc[0, "review_id"] = pd.NA

    with pytest.raises(ValidationError):

        handle_missing_values(sample_data)


def test_no_record_removal(sample_data):

    result = handle_missing_values(
        sample_data
    )

    assert len(result["data"]) == len(sample_data)

    assert result["summary"][
        "records_removed"
    ] == 0


def test_no_fabricated_values(sample_data):

    result = handle_missing_values(
        sample_data
    )

    assert result["summary"][
        "fabricated_values"
    ] == 0


def test_flipkart_null_preservation(sample_data):

    result = handle_missing_values(
        sample_data
    )

    fields = load_etl_config()[
        "flipkart_unavailable_fields"
    ]

    flipkart = result["data"].loc[
        result["data"]["platform"] == "Flipkart",
        fields
    ]

    assert flipkart.isna().all().all()


def test_invalid_schema(sample_data):

    invalid = sample_data.drop(
        columns=["rating"]
    )

    with pytest.raises(ValidationError):

        handle_missing_values(invalid)


def test_invalid_platform(sample_data):

    sample_data.loc[0, "platform"] = "Unknown"

    with pytest.raises(ValidationError):

        handle_missing_values(sample_data)


def test_missing_cell_reconciliation(sample_data):

    result = handle_missing_values(
        sample_data
    )

    summary = result["summary"]

    assert (
        summary["missing_cells_before"]
        == summary["missing_cells_after"]
    )


def test_platform_completeness_columns(sample_data):

    result = handle_missing_values(
        sample_data
    )

    completeness = result["summary"][
        "platform_completeness"
    ]

    assert completeness["Amazon"][
        "evaluated_columns"
    ] == 22

    assert completeness["Flipkart"][
        "evaluated_columns"
    ] == 10
