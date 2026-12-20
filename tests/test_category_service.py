
"""
ReviewNexus AI
Category Normalization Unit Tests
"""

import pandas as pd
import pytest

from services.etl.etl_config import (
    get_expected_columns,
    get_supported_categories
)

from services.etl.category_service import (
    load_category_mapping,
    normalize_match_text,
    find_category_matches,
    classify_category,
    handle_category_normalization
)

from services.exceptions import ValidationError

@pytest.fixture
def sample_data():

    products = [
        ("Amazon", "Electronics", "Samsung Smartphone"),
        ("Amazon", "Mobile Phones", "iPhone Protective Case"),
        ("Flipkart", "Laptops", "Gaming Laptop"),
        ("Flipkart", pd.NA, "Unknown Product")
    ]

    rows = []

    for i, (platform, category, name) in enumerate(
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
            "category": category,
            "review_text": "Good product",
            "rating": "5"
        })

        rows.append(row)

    return pd.DataFrame(
        rows,
        columns=get_expected_columns()
    ).astype("string")

@pytest.mark.parametrize(
    "name,expected",
    [
        ("Samsung Smartphone", "Smartphones"),
        ("Gaming Laptop", "Laptops"),
        ("Bluetooth Earbuds", "Headphones"),
        ("Fitness Smart Watch", "Smartwatches"),
        ("Android TV", "Smart TVs"),
        ("Bluetooth Speaker", "Speakers"),
        ("USB Charging Cable", "Electronic Accessories"),
        ("Digital Camera", "Other Electronics"),
        ("Unknown Product", "Unclassified"),
        ("iPhone Protective Case", "Electronic Accessories"),
        ("Laptop Charger", "Electronic Accessories"),
        ("Smart Watch Strap", "Electronic Accessories"),
        ("Wireless Mouse", "Electronic Accessories"),
        ("Phone Screen Protector", "Electronic Accessories"),
        ("MacBook", "Laptops"),
        ("Apple AirPods", "Headphones")
    ]
)
def test_product_classification(name, expected):

    result = classify_category(
        pd.NA,
        name
    )

    assert result["category"] == expected

def test_configuration_categories():

    mapping = load_category_mapping()

    assert set(mapping["categories"]) == set(
        get_supported_categories()
    )

def test_normalize_match_text():

    assert normalize_match_text(
        "  SMART-TV  "
    ) == "smart tv"

def test_missing_match_text():

    assert normalize_match_text(pd.NA) == ""

def test_word_boundary_matching():

    assert "Laptops" not in (
        find_category_matches("laptopbag")
    )

def test_category_hierarchy():

    result = classify_category(
        "Electronics",
        "Test Product",
        "Electronics > Computers > Laptops"
    )

    assert result["category"] == "Laptops"

def test_existing_category():

    result = classify_category(
        "Smartphones",
        "Test Product"
    )

    assert result["category"] == "Smartphones"

def test_source_category():

    result = classify_category(
        pd.NA,
        "Test Product",
        source_category="Electronics"
    )

    assert result["category"] == "Other Electronics"

def test_ambiguous_product():

    result = classify_category(
        pd.NA,
        "Laptop and Smartphone Bundle"
    )

    assert result["category"] == "Unclassified"
    assert result["requires_review"] is True

def test_conflicting_evidence():

    result = classify_category(
        "Laptops",
        "Samsung Smartphone"
    )

    assert result["requires_review"] is True

def test_original_data_unchanged(sample_data):

    original = sample_data.copy(deep=True)

    handle_category_normalization(sample_data)

    pd.testing.assert_frame_equal(
        sample_data,
        original
    )

def test_no_record_removal(sample_data):

    result = handle_category_normalization(
        sample_data
    )

    assert len(result["data"]) == len(sample_data)

def test_supported_output_categories(sample_data):

    result = handle_category_normalization(
        sample_data
    )

    assert result["data"]["category"].isin(
        get_supported_categories()
    ).all()

def test_review_ids_preserved(sample_data):

    result = handle_category_normalization(
        sample_data
    )

    assert result["data"]["review_id"].equals(
        sample_data["review_id"]
    )

def test_original_category_audit(sample_data):

    result = handle_category_normalization(
        sample_data
    )

    assert "original_category" in (
        result["audit"].columns
    )

    assert len(result["audit"]) == len(sample_data)

def test_unclassified_records(sample_data):

    result = handle_category_normalization(
        sample_data
    )

    assert result["summary"][
        "unclassified_records"
    ] == 1

def test_category_coverage(sample_data):

    result = handle_category_normalization(
        sample_data
    )

    assert result["summary"][
        "category_coverage_percentage"
    ] == 75.0

def test_distribution_reconciliation(sample_data):

    result = handle_category_normalization(
        sample_data
    )

    assert result["distribution"][
        "total_reviews"
    ].sum() == len(sample_data)

def test_non_category_columns_preserved(sample_data):

    result = handle_category_normalization(
        sample_data
    )

    columns = [
        column
        for column in sample_data.columns
        if column != "category"
    ]

    pd.testing.assert_frame_equal(
        result["data"][columns],
        sample_data[columns]
    )

def test_invalid_schema(sample_data):

    invalid = sample_data.drop(
        columns=["category"]
    )

    with pytest.raises(ValidationError):

        handle_category_normalization(invalid)

def test_duplicate_product_evidence(sample_data):

    extra = sample_data.iloc[[0]].copy()

    extra["review_id"] = "TEST5"

    combined = pd.concat(
        [sample_data, extra],
        ignore_index=True
    )

    result = handle_category_normalization(
        combined
    )

    assert len(result["data"]) == 5
    assert len(result["mapping"]) == 4

def test_product_category_conflict(sample_data):

    extra = sample_data.iloc[[0]].copy()

    extra["review_id"] = "TEST5"
    extra["category"] = "Laptops"
    extra["product_name"] = "Gaming Laptop"

    combined = pd.concat(
        [sample_data, extra],
        ignore_index=True
    )

    result = handle_category_normalization(
        combined
    )

    assert result["summary"][
        "product_category_conflicts"
    ] == 1