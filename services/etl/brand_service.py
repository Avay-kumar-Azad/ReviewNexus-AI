
"""
ReviewNexus AI
Day 5 - Brand Normalization Service
"""

import json
import re
import unicodedata

from functools import lru_cache
from pathlib import Path

import pandas as pd

from services.etl.etl_config import get_expected_columns
from services.exceptions import ValidationError
from services.logger_service import get_logger


logger = get_logger("ETL.Brands")

ROOT = Path(__file__).resolve().parents[2]

MAPPING_FILE = (
    ROOT / "configuration" / "brand_mapping.json"
)


# 1. Normalize matching text

def normalize_brand_text(value):

    if pd.isna(value):
        return ""

    text = unicodedata.normalize(
        "NFKC", str(value)
    ).casefold()

    text = re.sub(r"[\W_]+", " ", text)

    return re.sub(r"\s+", " ", text).strip()


# 2. Load brand mapping configuration

@lru_cache(maxsize=1)
def load_brand_mapping():

    with MAPPING_FILE.open(
        "r", encoding="utf-8"
    ) as file:

        return json.load(file)


# 3. Create brand alias lookup

@lru_cache(maxsize=1)
def get_brand_lookup():

    lookup = {}

    for brand, aliases in (
        load_brand_mapping()["brands"].items()
    ):

        for alias in [brand] + aliases:

            key = normalize_brand_text(alias)

            if not key:
                continue

            if key in lookup and lookup[key] != brand:

                raise ValidationError(
                    f"Conflicting brand alias: {key}"
                )

            lookup[key] = brand

    return lookup


# 4. Detect missing brand

def is_missing_brand(value):

    normalized = normalize_brand_text(value)

    missing_labels = {
        normalize_brand_text(label)
        for label in load_brand_mapping()[
            "missing_brand_labels"
        ]
    }

    return normalized in missing_labels


# 5. Find brand evidence in product name

def find_product_brand_matches(product_name):

    text = normalize_brand_text(product_name)

    if not text:
        return []

    excluded = {
        normalize_brand_text(alias)
        for alias in load_brand_mapping()[
            "excluded_inference_aliases"
        ]
    }

    matches = set()

    for alias, brand in get_brand_lookup().items():

        if alias in excluded:
            continue

        pattern = (
            r"(?<!\w)"
            + re.escape(alias)
            + r"(?!\w)"
        )

        if re.search(pattern, text):

            matches.add(brand)

    return sorted(matches)


# 6. Classify individual brand

def classify_brand(brand, product_name):

    lookup = get_brand_lookup()

    normalized = normalize_brand_text(brand)

    matches = find_product_brand_matches(
        product_name
    )

    # Preserve source brand when available.

    if not is_missing_brand(brand):

        canonical = lookup.get(normalized)

        if canonical is not None:

            conflict = bool(
                matches
                and (
                    canonical not in matches
                    or len(matches) > 1
                )
            )

            return {
                "brand": canonical,
                "method": "Known brand alias",
                "confidence": (
                    "Medium" if conflict else "High"
                ),
                "requires_review": conflict
            }

        # Preserve unfamiliar source brands.

        return {
            "brand": str(brand).strip(),
            "method": "Unmapped source brand",
            "confidence": "Low",
            "requires_review": True
        }

    # Avoid inferring the manufacturer from
    # accessory compatibility descriptions.

    name = normalize_brand_text(product_name)

    compatibility_pattern = (
        r"\b(?:compatible with|designed for|"
        r"case for|cover for|charger for|"
        r"replacement for|for)\b"
    )

    if re.search(compatibility_pattern, name):

        return {
            "brand": pd.NA,
            "method": "Compatibility ambiguity",
            "confidence": "Low",
            "requires_review": True
        }

    # Recover only from unique, leading brand evidence.

    if len(matches) == 1:

        candidate = matches[0]

        aliases = [
            alias
            for alias, canonical in lookup.items()
            if canonical == candidate
            and alias not in {
                normalize_brand_text(a)
                for a in load_brand_mapping()[
                    "excluded_inference_aliases"
                ]
            }
        ]

        leading_match = any(
            name == alias
            or name.startswith(alias + " ")
            for alias in aliases
        )

        if leading_match:

            return {
                "brand": candidate,
                "method": "Product name inference",
                "confidence": "Medium",
                "requires_review": True
            }

    if len(matches) > 1:

        return {
            "brand": pd.NA,
            "method": "Multiple brand matches",
            "confidence": "Low",
            "requires_review": True
        }

    return {
        "brand": pd.NA,
        "method": "Insufficient brand evidence",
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
            "Invalid brand service schema."
        )

    return True


# 8. Complete brand normalization workflow

def handle_brand_normalization(data):

    validate_input(data)

    logger.info("Brand normalization started.")

    result = data.copy(deep=True)

    evidence_columns = [
        "platform",
        "product_id",
        "brand",
        "product_name"
    ]

    unique_products = data[
        evidence_columns
    ].drop_duplicates()

    records = []

    for row in unique_products.itertuples(index=False):

        classification = classify_brand(
            row.brand,
            row.product_name
        )

        records.append({
            "platform": row.platform,
            "product_id": row.product_id,
            "brand": row.brand,
            "product_name": row.product_name,
            "normalized_brand": classification["brand"],
            "mapping_method": classification["method"],
            "confidence": classification["confidence"],
            "requires_review": classification[
                "requires_review"
            ]
        })

    mapping = pd.DataFrame(records)

    # Apply product-level evidence to review rows.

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
            "Brand mapping row count mismatch."
        )

    if not lookup["review_id"].reset_index(
        drop=True
    ).equals(
        data["review_id"].reset_index(drop=True)
    ):

        raise ValidationError(
            "Brand mapping changed review order."
        )

    result["brand"] = pd.array(
        lookup["normalized_brand"],
        dtype="string"
    )

    audit = lookup[
        [
            "review_id",
            "platform",
            "product_id",
            "brand",
            "normalized_brand",
            "mapping_method",
            "confidence",
            "requires_review"
        ]
    ].rename(
        columns={"brand": "original_brand"}
    )

    same_value = (
        audit["original_brand"]
        .eq(audit["normalized_brand"])
        .fillna(False)
    )

    both_missing = (
        audit["original_brand"].isna()
        & audit["normalized_brand"].isna()
    )

    audit["brand_changed"] = ~(
        same_value | both_missing
    )

    changed = audit.loc[
        audit["brand_changed"]
    ].copy()

    review_required = audit.loc[
        audit["requires_review"]
    ].copy()

    recovered = audit.loc[
        audit["mapping_method"]
        == "Product name inference"
    ].copy()

    missing = audit.loc[
        audit["normalized_brand"].isna()
    ].copy()

    unmapped = audit.loc[
        audit["mapping_method"]
        == "Unmapped source brand"
    ].copy()

    # Platform-wise brand distribution.

    distribution = (
        result.groupby(
            ["platform", "brand"],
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

    # Detect conflicting brands for one product.

    conflicts = (
        result.groupby(
            ["platform", "product_id"],
            dropna=False
        )["brand"]
        .nunique()
        .reset_index(name="brand_count")
    )

    conflicts = conflicts.loc[
        conflicts["brand_count"] > 1
    ].copy()

    method_summary = (
        audit.groupby(
            ["platform", "mapping_method", "confidence"]
        )
        .size()
        .reset_index(name="total_reviews")
    )

    # Verify untouched columns.

    untouched = [
        column
        for column in data.columns
        if column != "brand"
    ]

    if not result[untouched].equals(
        data[untouched]
    ):

        raise ValidationError(
            "Non-brand columns were modified."
        )

    summary = {
        "input_records": len(data),
        "output_records": len(result),
        "total_columns": len(result.columns),
        "configured_brands": len(
            load_brand_mapping()["brands"]
        ),
        "unique_brands_before": int(
            data["brand"].nunique()
        ),
        "unique_brands_after": int(
            result["brand"].nunique()
        ),
        "brand_changed_records": len(changed),
        "recovered_brand_records": len(recovered),
        "missing_brand_records": len(missing),
        "unmapped_brand_records": len(unmapped),
        "manual_review_records": len(review_required),
        "product_brand_conflicts": len(conflicts),
        "brand_coverage_percentage": round(
            result["brand"].notna().mean() * 100,
            2
        ),
        "records_removed": 0,
        "original_brand_audited": True,
        "non_brand_columns_preserved": True,
        "brand_normalization_completed": True,
        "final_transformation_completed": False
    }

    logger.info(
        "Brand normalization completed. "
        "Rows: %s | Recovered: %s",
        len(result),
        len(recovered)
    )

    return {
        "data": result,
        "mapping": mapping,
        "audit": audit,
        "changed_records": changed,
        "review_required": review_required,
        "recovered_records": recovered,
        "missing_records": missing,
        "unmapped_records": unmapped,
        "distribution": distribution,
        "method_summary": method_summary,
        "product_conflicts": conflicts,
        "summary": summary
    }
