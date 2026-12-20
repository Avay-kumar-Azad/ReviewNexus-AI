
"""
ReviewNexus AI
Day 4 - Flipkart Dataset Standardization

Convert Flipkart electronics reviews into the
22-column Amazon-compatible dataset schema.
"""

import hashlib
import json
import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIRECTORY = (
    PROJECT_ROOT / "data" / "raw" / "flipkart"
)

INPUT_FILE = (
    DATA_DIRECTORY / "flipkart_sampled_reviews.csv"
)

OUTPUT_FILE = (
    DATA_DIRECTORY / "flipkart_reviews.csv"
)

REPORT_FILE = (
    DATA_DIRECTORY / "flipkart_standardization_report.json"
)

SENTIMENT_FILE = (
    DATA_DIRECTORY / "flipkart_source_sentiment.csv"
)

BRAND_FILE = (
    DATA_DIRECTORY / "flipkart_brand_distribution.csv"
)

AMAZON_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "amazon"
    / "amazon_reviews.csv"
)


# ==================================================
# 2. STANDARD DATASET SCHEMA
# ==================================================

STANDARD_COLUMNS = [
    "review_id",
    "platform",
    "product_id",
    "product_asin",
    "product_name",
    "brand",
    "category",
    "source_category",
    "customer_id",
    "review_title",
    "review_text",
    "rating",
    "review_date",
    "review_timestamp",
    "helpful_votes",
    "verified_purchase",
    "product_price",
    "store",
    "product_average_rating",
    "product_rating_count",
    "product_categories",
    "metadata_matched"
]

REQUIRED_COLUMNS = {
    "product_name",
    "product_price",
    "rate",
    "review",
    "summary",
    "sentiment",
    "category",
    "source_row_number"
}


# ==================================================
# 3. BRAND IDENTIFICATION RULES
# ==================================================

BRAND_ALIASES = {
    "Apple": ["apple", "iphone", "macbook", "airpods"],
    "Samsung": ["samsung", "galaxy"],
    "OnePlus": ["oneplus", "one plus"],
    "Xiaomi": ["xiaomi", "redmi", "mi"],
    "POCO": ["poco"],
    "Realme": ["realme"],
    "Vivo": ["vivo"],
    "OPPO": ["oppo"],
    "Motorola": ["motorola", "moto"],
    "Google": ["google pixel"],
    "Infinix": ["infinix"],
    "Tecno": ["tecno"],
    "Nokia": ["nokia"],
    "HP": ["hp", "hewlett packard"],
    "Dell": ["dell"],
    "Lenovo": ["lenovo"],
    "ASUS": ["asus"],
    "Acer": ["acer"],
    "MSI": ["msi"],
    "Sony": ["sony"],
    "boAt": ["boat"],
    "JBL": ["jbl"],
    "Noise": ["noise"],
    "Fire-Boltt": ["fire-boltt", "fire boltt"],
    "Boult": ["boult"],
    "Zebronics": ["zebronics"],
    "Logitech": ["logitech"],
    "Portronics": ["portronics"],
    "Ambrane": ["ambrane"],
    "LG": ["lg"],
    "TCL": ["tcl"],
    "Hisense": ["hisense"],
    "Vu": ["vu"],
    "Philips": ["philips"],
    "Panasonic": ["panasonic"],
    "Sennheiser": ["sennheiser"],
    "Bose": ["bose"],
    "Skullcandy": ["skullcandy"],
    "SanDisk": ["sandisk"],
    "Kingston": ["kingston"],
    "Seagate": ["seagate"],
    "Western Digital": ["western digital", "wd"],
    "Corsair": ["corsair"],
    "Razer": ["razer"],
    "Jabra": ["jabra"],
    "Anker": ["anker"],
    "DIZO": ["dizo"],
    "Amazfit": ["amazfit"],
    "Garmin": ["garmin"],
    "Fitbit": ["fitbit"],
    "Honor": ["honor"],
    "Huawei": ["huawei"]
}


# ==================================================
# 4. LOAD SAMPLED DATASET
# ==================================================

def load_dataset():

    if not INPUT_FILE.is_file():

        raise FileNotFoundError(
            f"Sampled dataset not found: {INPUT_FILE}"
        )

    data = pd.read_csv(
        INPUT_FILE,
        low_memory=False
    )

    missing = REQUIRED_COLUMNS - set(data.columns)

    if missing:

        raise ValueError(
            f"Missing required columns: {missing}"
        )

    if data.empty:

        raise ValueError("Sampled dataset is empty.")

    if not data["source_row_number"].is_unique:

        raise ValueError(
            "Duplicate source row numbers found."
        )

    print("Sampled dataset loaded.")
    print("Total Rows:", f"{len(data):,}")
    print("Total Columns:", len(data.columns))

    return data


# ==================================================
# 5. TEXT STANDARDIZATION
# ==================================================

def clean_text(value):

    if pd.isna(value):

        return pd.NA

    value = unicodedata.normalize(
        "NFKC",
        str(value)
    )

    value = re.sub(
        r"\s+",
        " ",
        value
    ).strip()

    if not value:

        return pd.NA

    return value


def normalize_product_name(value):

    cleaned = clean_text(value)

    if pd.isna(cleaned):

        return None

    return cleaned.casefold()


# ==================================================
# 6. GENERATE PRODUCT IDENTIFIER
# ==================================================

def generate_product_id(product_name):

    normalized = normalize_product_name(
        product_name
    )

    if normalized is None:

        return pd.NA

    digest = hashlib.sha256(
        normalized.encode("utf-8")
    ).hexdigest()

    return "FKP_" + digest[:24].upper()


# ==================================================
# 7. BRAND EXTRACTION
# ==================================================

def extract_brand(product_name):

    normalized = normalize_product_name(
        product_name
    )

    if normalized is None:

        return pd.NA

    matches = set()

    for brand, aliases in BRAND_ALIASES.items():

        for alias in aliases:

            pattern = (
                r"(?<!\w)"
                + re.escape(alias)
                + r"(?!\w)"
            )

            if re.search(pattern, normalized):

                matches.add(brand)

                break

    # Multiple brand matches are ambiguous.
    # Do not guess the manufacturer.

    if len(matches) == 1:

        return next(iter(matches))

    return pd.NA


# ==================================================
# 8. PRODUCT PRICE CLEANING
# ==================================================

def clean_price(value):

    if pd.isna(value):

        return pd.NA

    text = str(value).strip()

    text = re.sub(
        r"^(?:₹|INR\s*|Rs\.?\s*)",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = text.replace(",", "").strip()

    if not re.fullmatch(
        r"\d+(?:\.\d+)?",
        text
    ):

        return pd.NA

    try:

        price = float(text)

        if not np.isfinite(price):

            return pd.NA

        if price < 0:

            return pd.NA

        return round(price, 2)

    except (ValueError, TypeError):

        return pd.NA


# ==================================================
# 9. GENERATE REVIEW IDENTIFIERS
# ==================================================

def generate_review_id(source_row_number):

    return f"FLK{int(source_row_number):08d}"


# ==================================================
# 10. STANDARDIZE FLIPKART DATASET
# ==================================================

def standardize_dataset(source):

    result = pd.DataFrame(
        index=source.index
    )

    # Review identifiers

    source_rows = pd.to_numeric(
        source["source_row_number"],
        errors="raise"
    )

    if (
        source_rows.isna().any()
        or not np.isfinite(source_rows).all()
        or not source_rows.mod(1).eq(0).all()
        or not source_rows.gt(0).all()
    ):

        raise ValueError(
            "Invalid source row numbers."
        )

    result["review_id"] = source_rows.apply(
        generate_review_id
    )

    result["platform"] = "Flipkart"

    # Product information

    result["product_name"] = (
        source["product_name"]
        .apply(clean_text)
    )

    result["product_id"] = (
        result["product_name"]
        .apply(generate_product_id)
    )

    result["brand"] = (
        result["product_name"]
        .apply(extract_brand)
    )

    result["category"] = (
        source["category"]
        .apply(clean_text)
    )

    # Review information
    # Assumption: Review is the short headline,
    # and Summary contains the longer feedback.

    short_review = (
        source["review"]
        .apply(clean_text)
    )

    detailed_review = (
        source["summary"]
        .apply(clean_text)
    )

    result["review_title"] = short_review

    result["review_text"] = (
        detailed_review.combine_first(
            short_review
        )
    )

    # Rating information

    result["rating"] = pd.to_numeric(
        source["rate"],
        errors="coerce"
    )

    valid_ratings = (
        result["rating"].between(1, 5)
        & result["rating"].mod(1).eq(0)
    ).fillna(False)

    if not valid_ratings.all():

        raise ValueError(
            "Invalid ratings found in sampled dataset."
        )

    result["rating"] = (
        result["rating"].astype("Int64")
    )

    # Price information

    result["product_price"] = (
        source["product_price"]
        .apply(clean_price)
        .astype("Float64")
    )

    # Missing source information
    # Never fabricate unavailable data.

    unavailable_columns = [
        "product_asin",
        "source_category",
        "customer_id",
        "review_date",
        "review_timestamp",
        "helpful_votes",
        "verified_purchase",
        "store",
        "product_average_rating",
        "product_rating_count",
        "product_categories",
        "metadata_matched"
    ]

    for column in unavailable_columns:

        result[column] = pd.NA

    # Apply exact Amazon-compatible column order.

    result = result[
        STANDARD_COLUMNS
    ].reset_index(drop=True)

    return result


# ==================================================
# 11. VALIDATE STANDARDIZED DATASET
# ==================================================

def validate_standardized_data(source, result):

    if len(source) != len(result):

        raise RuntimeError(
            "Row count changed during standardization."
        )

    if result.columns.tolist() != STANDARD_COLUMNS:

        raise RuntimeError(
            "Standard column order does not match."
        )

    if not result["review_id"].is_unique:

        raise RuntimeError(
            "Duplicate review IDs detected."
        )

    required_fields = [
        "review_id",
        "platform",
        "product_id",
        "product_name",
        "category",
        "review_text",
        "rating"
    ]

    for column in required_fields:

        if result[column].isna().any():

            raise ValueError(
                f"Missing required values: {column}"
            )

    if not result["platform"].eq("Flipkart").all():

        raise ValueError(
            "Invalid platform value detected."
        )

    if not result["rating"].isin(
        [1, 2, 3, 4, 5]
    ).all():

        raise ValueError(
            "Invalid rating value detected."
        )

    # Verify exact Amazon schema.

    if not AMAZON_FILE.is_file():

        raise FileNotFoundError(
            f"Amazon dataset not found: {AMAZON_FILE}"
        )

    amazon_columns = pd.read_csv(
        AMAZON_FILE,
        nrows=0
    ).columns.tolist()

    if amazon_columns != result.columns.tolist():

        raise RuntimeError(
            "Amazon and Flipkart schemas do not match."
        )

    print("\nSTANDARDIZATION VALIDATION")
    print("-" * 60)
    print("Row count preserved: PASS")
    print("Unique review IDs: PASS")
    print("Required fields: PASS")
    print("Rating validation: PASS")
    print("Platform validation: PASS")
    print("Amazon schema compatibility: PASS")


# ==================================================
# 12. PRESERVE ORIGINAL SENTIMENT LABELS
# ==================================================

def export_source_sentiment(source, result):

    sentiment_data = pd.DataFrame({

        "review_id": result["review_id"],

        "source_row_number": (
            source["source_row_number"]
            .reset_index(drop=True)
        ),

        "source_sentiment": (
            source["sentiment"]
            .reset_index(drop=True)
        )
    })

    sentiment_data.to_csv(
        SENTIMENT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    print("\nOriginal sentiment labels preserved.")


# ==================================================
# 13. BRAND DISTRIBUTION
# ==================================================

def export_brand_distribution(result):

    distribution = (
        result["brand"]
        .fillna("Unknown")
        .value_counts()
        .rename_axis("brand")
        .reset_index(name="review_count")
    )

    distribution["percentage"] = (
        distribution["review_count"]
        / len(result)
        * 100
    ).round(2)

    distribution.to_csv(
        BRAND_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    return distribution


# ==================================================
# 14. GENERATE STANDARDIZATION REPORT
# ==================================================

def generate_report(source, result):

    total_rows = len(result)

    known_brands = int(
        result["brand"].notna().sum()
    )

    available_prices = int(
        result["product_price"].notna().sum()
    )

    report = {
        "platform": "Flipkart",

        "input_rows": len(source),

        "output_rows": total_rows,

        "input_columns": len(source.columns),

        "output_columns": len(result.columns),

        "rows_preserved": (
            len(source) == total_rows
        ),

        "unique_review_ids": int(
            result["review_id"].nunique()
        ),

        "duplicate_review_ids": int(
            result["review_id"].duplicated().sum()
        ),

        "unique_product_ids": int(
            result["product_id"].nunique()
        ),

        "total_categories": int(
            result["category"].nunique()
        ),

        "known_brands": int(
            result["brand"].nunique()
        ),

        "reviews_with_known_brand": known_brands,

        "brand_coverage_percentage": round(
            known_brands / total_rows * 100,
            2
        ),

        "reviews_with_available_price": (
            available_prices
        ),

        "price_coverage_percentage": round(
            available_prices / total_rows * 100,
            2
        ),

        "average_rating": round(
            float(result["rating"].mean()),
            2
        ),

        "missing_values": {
            column: int(count)
            for column, count
            in result.isna().sum().items()
        },

        "category_distribution": {
            str(category): int(count)
            for category, count
            in result["category"]
            .value_counts().items()
        },

        "fully_missing_columns": [
            column
            for column in result.columns
            if result[column].isna().all()
        ],

        "standard_columns": STANDARD_COLUMNS,

        "amazon_schema_compatible": True,

        "limitations": [
            "Review IDs are generated from source rows.",
            "Product IDs are generated from product names.",
            "Product IDs are not official Flipkart IDs.",
            "Brand values are inferred from product names.",
            "Categories are keyword-inferred.",
            "Review and Summary field mapping requires "
            "source sample verification.",
            "Unavailable source fields remain NULL.",
            "Source sentiment labels are stored separately.",
            "Product price currency is not independently "
            "verified.",
            "No artificial review dates are generated."
        ]
    }

    with REPORT_FILE.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    return report


# ==================================================
# 15. MAIN WORKFLOW
# ==================================================

def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("FLIPKART DATASET STANDARDIZATION")
    print("=" * 65)

    print("\nSTEP 1: Loading Sampled Dataset")

    source = load_dataset()

    print("\nSTEP 2: Standardizing Columns")

    result = standardize_dataset(source)

    print("\nSTEP 3: Validating Dataset")

    validate_standardized_data(
        source,
        result
    )

    print("\nSTEP 4: Exporting Standardized Dataset")

    temporary_file = OUTPUT_FILE.with_suffix(
        ".part"
    )

    result.to_csv(
        temporary_file,
        index=False,
        encoding="utf-8-sig"
    )

    temporary_file.replace(
        OUTPUT_FILE
    )

    print("\nSTEP 5: Preserving Source Sentiment")

    export_source_sentiment(
        source,
        result
    )

    print("\nSTEP 6: Generating Reports")

    brand_distribution = (
        export_brand_distribution(result)
    )

    report = generate_report(
        source,
        result
    )

    print("\n" + "=" * 65)
    print("FINAL STANDARDIZATION SUMMARY")
    print("=" * 65)

    print(
        "Input Rows:",
        f"{report['input_rows']:,}"
    )

    print(
        "Output Rows:",
        f"{report['output_rows']:,}"
    )

    print(
        "Input Columns:",
        report["input_columns"]
    )

    print(
        "Output Columns:",
        report["output_columns"]
    )

    print(
        "Unique Review IDs:",
        f"{report['unique_review_ids']:,}"
    )

    print(
        "Duplicate Review IDs:",
        report["duplicate_review_ids"]
    )

    print(
        "Unique Product IDs:",
        report["unique_product_ids"]
    )

    print(
        "Total Categories:",
        report["total_categories"]
    )

    print(
        "Known Brands:",
        report["known_brands"]
    )

    print(
        "Brand Coverage:",
        report["brand_coverage_percentage"],
        "%"
    )

    print(
        "Price Coverage:",
        report["price_coverage_percentage"],
        "%"
    )

    print(
        "Average Rating:",
        report["average_rating"]
    )

    print(
        "Amazon Schema Compatible:",
        report["amazon_schema_compatible"]
    )

    print("\nCATEGORY DISTRIBUTION")

    print(
        result["category"]
        .value_counts()
        .to_string()
    )

    print("\nTOP 15 BRAND VALUES")

    print(
        brand_distribution
        .head(15)
        .to_string(index=False)
    )

    print("\nMISSING VALUES")

    print(
        result.isna().sum().to_string()
    )

    print("\nDATASET PREVIEW")

    preview_columns = [
        "review_id",
        "product_id",
        "product_name",
        "brand",
        "category",
        "rating",
        "product_price"
    ]

    print(
        result[preview_columns]
        .head(5)
        .to_string(index=False)
    )

    print("\nGENERATED FILES")

    print(OUTPUT_FILE)
    print(REPORT_FILE)
    print(SENTIMENT_FILE)
    print(BRAND_FILE)

    print("\n" + "=" * 65)
    print("FLIPKART STANDARDIZATION COMPLETED")
    print("=" * 65)

    print("Original and sampled datasets unchanged.")


if __name__ == "__main__":
    main()
