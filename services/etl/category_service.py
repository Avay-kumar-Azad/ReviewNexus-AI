
"""
ReviewNexus AI
Day 5 - Category Normalization Service
"""

import json
import re
import unicodedata

from functools import lru_cache
from pathlib import Path

import pandas as pd

from services.etl.etl_config import (
    get_expected_columns,
    get_supported_categories
)

from services.exceptions import ValidationError
from services.logger_service import get_logger


logger = get_logger("ETL.Categories")

ROOT = Path(__file__).resolve().parents[2]

MAPPING_FILE = (
    ROOT / "configuration" / "category_mapping.json"
)


# 1. Load category configuration

@lru_cache(maxsize=1)
def load_category_mapping():

    with MAPPING_FILE.open(
        "r", encoding="utf-8"
    ) as file:

        mapping = json.load(file)

    if set(mapping["categories"]) != set(
        get_supported_categories()
    ):

        raise ValidationError(
            "Category mapping configuration mismatch."
        )

    return mapping


# 2. Normalize text for matching

def normalize_match_text(value):

    if pd.isna(value):
        return ""

    text = unicodedata.normalize(
        "NFKC", str(value)
    ).casefold()

    text = re.sub(
        r"[\W_]+",
        " ",
        text
    )

    return re.sub(
        r"\s+",
        " ",
        text
    ).strip()


# 3. Compile category keyword patterns

@lru_cache(maxsize=1)
def get_category_patterns():

    mapping = load_category_mapping()

    patterns = {}

    for category, keywords in (
        mapping["categories"].items()
    ):

        normalized = [
            normalize_match_text(keyword)
            for keyword in keywords
        ]

        normalized = [
            keyword
            for keyword in normalized
            if keyword
        ]

        if not normalized:
            continue

        alternatives = "|".join(
            re.escape(keyword)
            for keyword in sorted(
                normalized,
                key=len,
                reverse=True
            )
        )

        patterns[category] = re.compile(
            r"(?<!\w)(?:" + alternatives + r")(?!\w)"
        )

    return patterns


# 4. Find matching categories

def find_category_matches(value):

    text = normalize_match_text(value)

    if not text:
        return []

    matches = []

    for category, pattern in (
        get_category_patterns().items()
    ):

        if pattern.search(text):

            matches.append(category)

    # Broad electronics evidence should not
    # override a more specific category.

    if len(matches) > 1:

        matches = [
            category
            for category in matches
            if category != "Other Electronics"
        ]

    return matches


# 5. Detect accessory context

def has_accessory_context(value):

    text = normalize_match_text(value)

    if not text:
        return False

    accessory_pattern = (
        get_category_patterns().get(
            "Electronic Accessories"
        )
    )

    return bool(
        accessory_pattern
        and accessory_pattern.search(text)
    )


# 6. Classify individual product

def classify_category(
    category,
    product_name,
    product_categories=pd.NA,
    source_category=pd.NA
):

    name_matches = find_category_matches(
        product_name
    )

    category_matches = find_category_matches(
        category
    )

    hierarchy_matches = find_category_matches(
        product_categories
    )

    source_matches = find_category_matches(
        source_category
    )

    # Accessory product names receive priority.

    if has_accessory_context(product_name):

        return {
            "category": "Electronic Accessories",
            "method": "Accessory context",
            "confidence": "Medium",
            "requires_review": len(name_matches) > 1
        }

    # Check the most specific hierarchy level first.

    if not pd.isna(product_categories):

        hierarchy = re.split(
            r"\s*>\s*",
            str(product_categories)
        )

        for level in reversed(hierarchy):

            matches = find_category_matches(level)

            if (
                len(matches) == 1
                and matches[0] != "Other Electronics"
            ):

                selected = matches[0]

                conflict = bool(
                    name_matches
                    and selected not in name_matches
                    and "Other Electronics"
                    not in name_matches
                )

                return {
                    "category": selected,
                    "method": "Category hierarchy",
                    "confidence": (
                        "Medium" if conflict else "High"
                    ),
                    "requires_review": conflict
                }

    # Preserve recognized specific source categories.

    if (
        len(category_matches) == 1
        and category_matches[0] != "Other Electronics"
    ):

        selected = category_matches[0]

        conflict = bool(
            name_matches
            and selected not in name_matches
        )

        return {
            "category": selected,
            "method": "Existing category",
            "confidence": (
                "Medium" if conflict else "High"
            ),
            "requires_review": conflict
        }

    # Product-name evidence.

    if len(name_matches) == 1:

        return {
            "category": name_matches[0],
            "method": "Product name",
            "confidence": "Medium",
            "requires_review": False
        }

    if len(name_matches) > 1:

        return {
            "category": "Unclassified",
            "method": "Ambiguous product name",
            "confidence": "Low",
            "requires_review": True
        }

    # Source category evidence.

    if len(source_matches) == 1:

        return {
            "category": source_matches[0],
            "method": "Source category",
            "confidence": "Medium",
            "requires_review": False
        }

    # Broad electronics classification.

    if "Other Electronics" in (
        category_matches + hierarchy_matches
    ):

        return {
            "category": "Other Electronics",
            "method": "Broad electronics category",
            "confidence": "Low",
            "requires_review": True
        }

    # No sufficient evidence.

    return {
        "category": "Unclassified",
        "method": "No reliable match",
        "confidence": "Low",
        "requires_review": True
    }


# 7. Validate input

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
            "Invalid category service schema."
        )

    return True


# 8. Complete category normalization workflow

def handle_category_normalization(data):

    validate_input(data)

    logger.info(
        "Category normalization started."
    )

    result = data.copy(deep=True)

    records = []

    # Classify each unique evidence combination once.

    evidence_columns = [
        "platform",
        "product_id",
        "category",
        "product_name",
        "product_categories",
        "source_category"
    ]

    unique_products = data[
        evidence_columns
    ].drop_duplicates()

    for row in unique_products.itertuples(
        index=False
    ):

        classification = classify_category(
            category=row.category,
            product_name=row.product_name,
            product_categories=row.product_categories,
            source_category=row.source_category
        )

        records.append({
            "platform": row.platform,
            "product_id": row.product_id,
            "category": row.category,
            "product_name": row.product_name,
            "product_categories":
                row.product_categories,
            "source_category":
                row.source_category,
            "normalized_category":
                classification["category"],
            "mapping_method":
                classification["method"],
            "confidence":
                classification["confidence"],
            "requires_review":
                classification["requires_review"]
        })

    mapping = pd.DataFrame(records)

    # Merge mapping evidence back to review records.

    lookup = data[
        ["review_id"] + evidence_columns
    ].merge(
        mapping,
        on=evidence_columns,
        how="left",
        validate="many_to_one",
        sort=False
    )

    if len(lookup) != len(data):

        raise ValidationError(
            "Category mapping row count mismatch."
        )

    if not lookup["review_id"].reset_index(
        drop=True
    ).equals(
        data["review_id"].reset_index(drop=True)
    ):

        raise ValidationError(
            "Category mapping changed review order."
        )

    result["category"] = pd.array(
        lookup["normalized_category"],
        dtype="string"
    )

    supported = get_supported_categories()

    if not result["category"].isin(
        supported
    ).all():

        raise ValidationError(
            "Unsupported normalized category detected."
        )

    # Preserve original category in the audit report.

    audit = lookup[
        [
            "review_id",
            "platform",
            "product_id",
            "category",
            "normalized_category",
            "mapping_method",
            "confidence",
            "requires_review"
        ]
    ].rename(
        columns={
            "category": "original_category"
        }
    )

    audit["category_changed"] = ~(
        audit["original_category"]
        .eq(audit["normalized_category"])
        .fillna(False)
    )

    changed = audit.loc[
        audit["category_changed"]
    ].copy()

    review_required = audit.loc[
        audit["requires_review"]
    ].copy()

    unclassified = audit.loc[
        audit["normalized_category"]
        == "Unclassified"
    ].copy()

    # Platform category distribution.

    distribution = (
        result.groupby(
            ["platform", "category"],
            dropna=False
        )
        .size()
        .reset_index(name="total_reviews")
    )

    distribution["platform_percentage"] = (
        distribution["total_reviews"]
        / distribution.groupby("platform")[
            "total_reviews"
        ].transform("sum")
        * 100
    ).round(2)

    method_summary = (
        audit.groupby(
            ["platform", "mapping_method", "confidence"]
        )
        .size()
        .reset_index(name="total_reviews")
    )

    # Detect inconsistent category assignments
    # for the same platform-specific product.

    conflicts = (
        result.groupby(
            ["platform", "product_id"],
            dropna=False
        )["category"]
        .nunique()
        .reset_index(name="category_count")
    )

    conflicts = conflicts.loc[
        conflicts["category_count"] > 1
    ].copy()

    # Verify other columns remain unchanged.

    untouched = [
        column
        for column in data.columns
        if column != "category"
    ]

    if not result[untouched].equals(
        data[untouched]
    ):

        raise ValidationError(
            "Non-category columns were modified."
        )

    summary = {
        "input_records": len(data),
        "output_records": len(result),
        "total_columns": len(result.columns),
        "supported_categories": len(supported),
        "observed_categories": int(
            result["category"].nunique()
        ),
        "category_changed_records": len(changed),
        "unclassified_records": len(unclassified),
        "other_electronics_records": int(
            result["category"]
            .eq("Other Electronics")
            .sum()
        ),
        "manual_review_records": len(
            review_required
        ),
        "product_category_conflicts": len(
            conflicts
        ),
        "category_coverage_percentage": round(
            (len(result) - len(unclassified))
            / len(result) * 100,
            2
        ),
        "records_removed": 0,
        "original_category_audited": True,
        "non_category_columns_preserved": True,
        "category_normalization_completed": True,
        "final_transformation_completed": False
    }

    logger.info(
        "Category normalization completed. "
        "Rows: %s | Unclassified: %s",
        len(result),
        len(unclassified)
    )

    return {
        "data": result,
        "mapping": mapping,
        "audit": audit,
        "changed_records": changed,
        "review_required": review_required,
        "unclassified_records": unclassified,
        "distribution": distribution,
        "method_summary": method_summary,
        "product_conflicts": conflicts,
        "summary": summary
    }
