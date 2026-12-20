
"""
ReviewNexus AI
Duplicate Investigation Unit Tests
"""

import pandas as pd
import pytest

from services.etl.etl_config import (
    get_expected_columns
)

from services.etl.duplicate_service import (
    detect_duplicate_review_ids,
    detect_platform_duplicates,
    generate_group_id,
    analyze_repeated_feedback,
    handle_duplicates
)

from services.exceptions import ValidationError


@pytest.fixture
def sample_data():

    rows = []

    for i, platform in enumerate(
        ["Amazon", "Amazon", "Flipkart", "Flipkart"]
    ):

        row = {
            column: pd.NA
            for column in get_expected_columns()
        }

        row.update({
            "review_id": f"TEST{i + 1}",
            "platform": platform,
            "product_id": "PRODUCT1",
            "product_name": "Test Smartphone",
            "brand": "Test Brand",
            "category": "Smartphones",
            "review_title": "Excellent",
            "review_text": "Very good product",
            "rating": "5"
        })

        if platform == "Amazon":

            row["customer_id"] = "CUSTOMER1"
            row["review_timestamp"] = "1700000000000"

        rows.append(row)

    return pd.DataFrame(
        rows,
        columns=get_expected_columns()
    ).astype("string")


def test_unique_review_ids(sample_data):

    assert detect_duplicate_review_ids(
        sample_data
    ).empty


def test_duplicate_review_ids(sample_data):

    sample_data.loc[1, "review_id"] = "TEST1"

    assert len(
        detect_duplicate_review_ids(sample_data)
    ) == 2


def test_duplicate_ids_stop_pipeline(sample_data):

    sample_data.loc[1, "review_id"] = "TEST1"

    with pytest.raises(ValidationError):

        handle_duplicates(sample_data)


def test_amazon_duplicate_candidates(sample_data):

    result = detect_platform_duplicates(
        sample_data,
        "Amazon"
    )

    assert len(result) == 2


def test_flipkart_duplicate_candidates(sample_data):

    result = detect_platform_duplicates(
        sample_data,
        "Flipkart"
    )

    assert len(result) == 2


def test_amazon_confidence(sample_data):

    result = detect_platform_duplicates(
        sample_data,
        "Amazon"
    )

    assert result["confidence"].eq(
        "High-confidence candidate"
    ).all()


def test_flipkart_confidence(sample_data):

    result = detect_platform_duplicates(
        sample_data,
        "Flipkart"
    )

    assert result["confidence"].eq(
        "Potential duplicate"
    ).all()


def test_different_customers_preserved(sample_data):

    sample_data.loc[1, "customer_id"] = "CUSTOMER2"

    result = detect_platform_duplicates(
        sample_data,
        "Amazon"
    )

    assert result.empty


def test_different_timestamps(sample_data):

    sample_data.loc[1, "review_timestamp"] = "1700000000001"

    result = detect_platform_duplicates(
        sample_data,
        "Amazon"
    )

    assert result.empty


def test_missing_customer_evidence(sample_data):

    sample_data.loc[1, "customer_id"] = pd.NA

    result = detect_platform_duplicates(
        sample_data,
        "Amazon"
    )

    assert result.empty


def test_missing_timestamp_evidence(sample_data):

    sample_data.loc[1, "review_timestamp"] = pd.NA

    result = detect_platform_duplicates(
        sample_data,
        "Amazon"
    )

    assert result.empty


def test_missing_review_text(sample_data):

    sample_data.loc[2, "review_text"] = pd.NA

    result = detect_platform_duplicates(
        sample_data,
        "Flipkart"
    )

    assert result.empty


def test_different_products(sample_data):

    sample_data.loc[3, "product_id"] = "PRODUCT2"

    result = detect_platform_duplicates(
        sample_data,
        "Flipkart"
    )

    assert result.empty


def test_different_ratings(sample_data):

    sample_data.loc[3, "rating"] = "1"

    result = detect_platform_duplicates(
        sample_data,
        "Flipkart"
    )

    assert result.empty


def test_group_id_is_reproducible():

    first = generate_group_id(
        "Amazon",
        ("PRODUCT1", "Good")
    )

    second = generate_group_id(
        "Amazon",
        ("PRODUCT1", "Good")
    )

    assert first == second


def test_group_id_platform_separation():

    amazon = generate_group_id(
        "Amazon",
        ("PRODUCT1", "Good")
    )

    flipkart = generate_group_id(
        "Flipkart",
        ("PRODUCT1", "Good")
    )

    assert amazon != flipkart


def test_no_record_removal(sample_data):

    result = handle_duplicates(sample_data)

    assert len(result["data"]) == 4

    assert result["summary"]["records_removed"] == 0


def test_original_data_unchanged(sample_data):

    original = sample_data.copy(deep=True)

    result = handle_duplicates(sample_data)

    pd.testing.assert_frame_equal(
        sample_data,
        original
    )

    pd.testing.assert_frame_equal(
        result["data"],
        original
    )


def test_candidate_group_count(sample_data):

    result = handle_duplicates(sample_data)

    assert result["summary"][
        "total_candidate_groups"
    ] == 2


def test_candidate_record_count(sample_data):

    result = handle_duplicates(sample_data)

    assert result["summary"][
        "total_candidate_records"
    ] == 4


def test_repeated_feedback_analysis(sample_data):

    result = analyze_repeated_feedback(
        sample_data
    )

    assert len(result) == 2

    assert result[
        "repeated_text_records"
    ].sum() == 4


def test_automatic_deletion_disabled(sample_data):

    result = handle_duplicates(sample_data)

    assert result["summary"][
        "automatic_duplicate_deletion"
    ] is False


def test_invalid_schema(sample_data):

    invalid = sample_data.drop(
        columns=["rating"]
    )

    with pytest.raises(ValidationError):

        handle_duplicates(invalid)


def test_invalid_platform(sample_data):

    sample_data.loc[0, "platform"] = "Unknown"

    with pytest.raises(ValidationError):

        handle_duplicates(sample_data)


def test_no_duplicate_candidates(sample_data):

    sample_data.loc[1, "customer_id"] = "CUSTOMER2"
    sample_data.loc[3, "review_text"] = "Different feedback"

    result = handle_duplicates(sample_data)

    assert result["candidates"].empty

    assert result["summary"][
        "manual_investigation_required"
    ] is False
