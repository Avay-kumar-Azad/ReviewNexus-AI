
"""
ReviewNexus AI
Brand Normalization Unit Tests
"""

import pandas as pd
import pytest

from services.etl.etl_config import (
    get_expected_columns
)

from services.etl.brand_service import (
    load_brand_mapping,
    normalize_brand_text,
    get_brand_lookup,
    classify_brand,
    find_product_brand_matches,
    is_missing_brand,
    handle_brand_normalization
)

from services.exceptions import ValidationError


@pytest.fixture
def sample_data():

    products = [
        ("Amazon", "SAMSUNG", "Samsung Smartphone"),
        ("Amazon", "Hewlett Packard", "HP Laptop"),
        ("Flipkart", pd.NA, "Sony Headphones"),
        ("Flipkart", pd.NA, "Unknown Product")
    ]

    rows = []

    for i, (platform, brand, name) in enumerate(
        products
    ):

        row = {
            column: pd.NA
            for column in get_expected_columns()
        }

        row.update({
            "review_id": f"TEST{i + 1}",
            "platform": platform,
            "product_id": f"PRODUCT{i + 1}",
            "product_name": name,
            "brand": brand,
            "category": "Other Electronics",
            "review_text": "Good product",
            "rating": "5"
        })

        rows.append(row)

    return pd.DataFrame(
        rows,
        columns=get_expected_columns()
    ).astype("string")


@pytest.mark.parametrize(
    "original,expected",
    [
        ("SAMSUNG", "Samsung"),
        ("Samsung Electronics", "Samsung"),
        ("APPLE INC.", "Apple"),
        ("One Plus", "OnePlus"),
        ("Hewlett Packard", "HP"),
        ("Dell Technologies", "Dell"),
        ("LENOVO", "Lenovo"),
        ("BOAT", "boAt"),
        ("REALME", "realme"),
        ("Xiaomi Corporation", "Xiaomi"),
        ("Fire Boltt", "Fire-Boltt"),
        ("SAN DISK", "SanDisk"),
        ("ASUSTEK", "ASUS"),
        ("AmazonBasics", "Amazon Basics"),
        ("REDMI", "Redmi")
    ]
)
def test_brand_alias(original, expected):

    assert classify_brand(
        original, ""
    )["brand"] == expected


@pytest.mark.parametrize(
    "value",
    [None, pd.NA, "", "unknown", "N/A"]
)
def test_missing_brand(value):

    assert is_missing_brand(value)


def test_normalize_brand_text():

    assert normalize_brand_text(
        "  HP Inc. "
    ) == "hp inc"


def test_brand_configuration():

    assert len(
        load_brand_mapping()["brands"]
    ) == 60


def test_alias_lookup():

    assert get_brand_lookup()[
        "hewlett packard"
    ] == "HP"


def test_product_brand_recovery():

    result = classify_brand(
        None,
        "Samsung Galaxy Smartphone"
    )

    assert result["brand"] == "Samsung"
    assert result["requires_review"] is True


def test_multiple_brand_matches():

    result = classify_brand(
        None,
        "Samsung Sony Product"
    )

    assert pd.isna(result["brand"])


def test_unknown_product():

    result = classify_brand(
        None,
        "Unknown Product"
    )

    assert pd.isna(result["brand"])


def test_unknown_source_brand_preserved():

    result = classify_brand(
        "Example Brand",
        "Example Product"
    )

    assert result["brand"] == "Example Brand"


def test_source_brand_conflict():

    result = classify_brand(
        "Samsung",
        "Sony Headphones"
    )

    assert result["brand"] == "Samsung"
    assert result["requires_review"] is True


def test_word_boundary():

    assert "HP" not in (
        find_product_brand_matches("shop")
    )


def test_accessory_compatibility():

    result = classify_brand(
        None,
        "Case for Samsung Galaxy"
    )

    assert pd.isna(result["brand"])


def test_ambiguous_alias():

    result = classify_brand(
        None,
        "Nothing special"
    )

    assert pd.isna(result["brand"])


def test_original_data_unchanged(sample_data):

    original = sample_data.copy(deep=True)

    handle_brand_normalization(sample_data)

    pd.testing.assert_frame_equal(
        sample_data,
        original
    )


def test_no_record_removal(sample_data):

    result = handle_brand_normalization(
        sample_data
    )

    assert len(result["data"]) == 4


def test_review_ids_preserved(sample_data):

    result = handle_brand_normalization(
        sample_data
    )

    assert result["data"]["review_id"].equals(
        sample_data["review_id"]
    )


def test_recovered_brand_count(sample_data):

    result = handle_brand_normalization(
        sample_data
    )

    assert result["summary"][
        "recovered_brand_records"
    ] == 1


def test_missing_brand_count(sample_data):

    result = handle_brand_normalization(
        sample_data
    )

    assert result["summary"][
        "missing_brand_records"
    ] == 1


def test_brand_coverage(sample_data):

    result = handle_brand_normalization(
        sample_data
    )

    assert result["summary"][
        "brand_coverage_percentage"
    ] == 75.0


def test_original_brand_audit(sample_data):

    result = handle_brand_normalization(
        sample_data
    )

    assert "original_brand" in (
        result["audit"].columns
    )

    assert len(result["audit"]) == 4


def test_distribution_reconciliation(sample_data):

    result = handle_brand_normalization(
        sample_data
    )

    assert result["distribution"][
        "total_reviews"
    ].sum() == 4


def test_non_brand_columns_preserved(sample_data):

    result = handle_brand_normalization(
        sample_data
    )

    columns = [
        column
        for column in sample_data.columns
        if column != "brand"
    ]

    pd.testing.assert_frame_equal(
        result["data"][columns],
        sample_data[columns]
    )


def test_invalid_schema(sample_data):

    invalid = sample_data.drop(
        columns=["brand"]
    )

    with pytest.raises(ValidationError):

        handle_brand_normalization(invalid)


def test_product_brand_conflict(sample_data):

    extra = sample_data.iloc[[0]].copy()

    extra["review_id"] = "TEST5"
    extra["brand"] = "Sony"

    combined = pd.concat(
        [sample_data, extra],
        ignore_index=True
    )

    result = handle_brand_normalization(
        combined
    )

    assert result["summary"][
        "product_brand_conflicts"
    ] == 1
