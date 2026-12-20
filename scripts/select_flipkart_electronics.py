
"""
ReviewNexus AI
Day 4 - Flipkart Electronics Category Selection
and Proportional Review Sampling

Source: Original Flipkart customer review dataset
"""

import json
import re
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
    DATA_DIRECTORY / "flipkart_reviews_original.csv"
)

ELECTRONICS_FILE = (
    DATA_DIRECTORY / "flipkart_electronics_reviews.csv"
)

SAMPLE_FILE = (
    DATA_DIRECTORY / "flipkart_sampled_reviews.csv"
)

REPORT_FILE = (
    DATA_DIRECTORY / "flipkart_sampling_report.json"
)

CATEGORY_FILE = (
    DATA_DIRECTORY / "flipkart_category_distribution.csv"
)

UNCLASSIFIED_FILE = (
    DATA_DIRECTORY / "flipkart_unclassified_products.csv"
)

TARGET_REVIEWS = 20000

RANDOM_SEED = 42


# ==================================================
# 2. CATEGORY CLASSIFICATION RULES
# ==================================================

CATEGORY_PATTERNS = {

    "Electronic Accessories": [
        r"\bpower\s*bank\b",
        r"\bchargers?\b",
        r"\bcharging\s+cable\b",
        r"\busb\s+cable\b",
        r"\bkeyboard\b",
        r"\bmouse\b",
        r"\bpendrive\b",
        r"\bpen\s+drive\b",
        r"\bmemory\s+card\b",
        r"\bssd\b",
        r"\bhard\s+drive\b",
        r"\bwebcam\b",
        r"\bmobile\s+cover\b",
        r"\bback\s+cover\b",
        r"\btempered\s+glass\b",
        r"\bscreen\s+protector\b",
        r"\blaptop\s+stand\b",
        r"\blaptop\s+bag\b",
        r"\badapter\b",
        r"\bmobile\s+holder\b",
        r"\bwatch\s+strap\b",
        r"\bphone\s+case\b"
    ],

    "Headphones": [
        r"\bheadphones?\b",
        r"\bearphones?\b",
        r"\bearbuds?\b",
        r"\bneckbands?\b",
        r"\bheadsets?\b",
        r"\bairpods?\b",
        r"\btws\b",
        r"\brockerz\b",
        r"\bairdopes\b"
    ],

    "Smartwatches": [
        r"\bsmart\s*watch(?:es)?\b",
        r"\bfitness\s+band\b",
        r"\bfitness\s+tracker\b",
        r"\bgalaxy\s+watch\b",
        r"\bapple\s+watch\b",
        r"\bcolorfit\b",
        r"\bmi\s+band\b"
    ],

    "Smart TVs": [
        r"\bsmart\s+tv\b",
        r"\bandroid\s+tv\b",
        r"\bled\s+tv\b",
        r"\boled\s+tv\b",
        r"\bqled\s+tv\b",
        r"\btelevision\b",
        r"\bbravia\b",
        r"\b4k\s+tv\b"
    ],

    "Speakers": [
        r"\bspeakers?\b",
        r"\bsound\s*bar\b",
        r"\bhome\s+theat(?:re|er)\b",
        r"\bsubwoofer\b"
    ],

    "Laptops": [
        r"\blaptops?\b",
        r"\bnotebook\s+computer\b",
        r"\bmacbook\b",
        r"\bchromebook\b",
        r"\bideapad\b",
        r"\bthinkpad\b",
        r"\bvivobook\b",
        r"\bzenbook\b",
        r"\binspiron\b",
        r"\bthinkbook\b",
        r"\bhp\s+pavilion\b",
        r"\bacer\s+aspire\b"
    ],

    "Smartphones": [
        r"\bsmart\s*phones?\b",
        r"\bmobile\s+phones?\b",
        r"\biphone\b",
        r"\bredmi\b",
        r"\bpoco\b",
        r"\bsamsung\s+galaxy\b",
        r"\brealme\s+(?:narzo|gt|c\d+|\d+)\b",
        r"\boneplus\s+(?:nord|\d+)\b",
        r"\bvivo\s+[vytx]\d+\b",
        r"\boppo\s+(?:reno|a\d+|f\d+)\b",
        r"\bmoto\s+[ge]\d+\b",
        r"\bgoogle\s+pixel\b",
        r"\binfinix\s+(?:hot|note|zero|smart)\b"
    ]
}

EXCLUSION_PATTERN = re.compile(
    r"\b(?:"
    r"replacement\s+strap|"
    r"watch\s+case|"
    r"earbud\s+case|"
    r"headphone\s+stand|"
    r"tv\s+remote|"
    r"tv\s+cover|"
    r"wall\s+mount|"
    r"toy\s+phone"
    r")\b",
    flags=re.IGNORECASE
)

COMPILED_PATTERNS = {
    category: re.compile(
        "|".join(patterns),
        flags=re.IGNORECASE
    )
    for category, patterns
    in CATEGORY_PATTERNS.items()
}


# ==================================================
# 3. LOAD ORIGINAL DATASET
# ==================================================

def normalize_column(column):

    column = str(column).strip().lower()

    column = re.sub(
        r"\s+",
        "_",
        column
    )

    if column == "reviews":
        column = "review"

    return column


def load_dataset():

    if not INPUT_FILE.is_file():

        raise FileNotFoundError(
            f"Original dataset not found: {INPUT_FILE}"
        )

    data = pd.read_csv(
        INPUT_FILE,
        low_memory=False
    )

    data.columns = [
        normalize_column(column)
        for column in data.columns
    ]

    required_columns = {
        "product_name",
        "product_price",
        "rate",
        "review",
        "summary",
        "sentiment"
    }

    missing = (
        required_columns - set(data.columns)
    )

    if missing:

        raise ValueError(
            f"Missing columns: {missing}"
        )

    if data.columns.duplicated().any():

        raise ValueError(
            "Duplicate normalized column names."
        )

    if data.empty:

        raise ValueError("Original dataset is empty.")

    print("Original dataset loaded.")
    print("Total Rows:", f"{len(data):,}")
    print("Total Columns:", len(data.columns))

    return data


# ==================================================
# 4. CLASSIFY PRODUCT CATEGORY
# ==================================================

def classify_category(product_name):

    if pd.isna(product_name):

        return "Unclassified"

    name = str(product_name).strip()

    if not name:

        return "Unclassified"

    if EXCLUSION_PATTERN.search(name):

        return "Unclassified"

    for category, pattern in COMPILED_PATTERNS.items():

        if pattern.search(name):

            return category

    return "Unclassified"


# ==================================================
# 5. IDENTIFY ELECTRONICS REVIEWS
# ==================================================

def select_electronics(data):

    working = data.copy()

    # Preserve original source row position.
    working["source_row_number"] = (
        np.arange(1, len(working) + 1)
    )

    working["category"] = (
        working["product_name"]
        .apply(classify_category)
    )

    unclassified = working[
        working["category"] == "Unclassified"
    ]

    unclassified_products = (
        unclassified.groupby(
            "product_name",
            dropna=False
        )
        .size()
        .reset_index(name="review_count")
        .sort_values(
            "review_count",
            ascending=False
        )
    )

    unclassified_products.to_csv(
        UNCLASSIFIED_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    electronics = working[
        working["category"] != "Unclassified"
    ].copy()

    print("\nCATEGORY CLASSIFICATION")
    print("-" * 60)

    print(
        working["category"]
        .value_counts()
        .to_string()
    )

    print(
        "\nElectronics Candidate Reviews:",
        f"{len(electronics):,}"
    )

    return electronics


# ==================================================
# 6. VALIDATE ELECTRONICS RECORDS
# ==================================================

def validate_reviews(data):

    working = data.copy()

    original_count = len(working)

    # Remove exact duplicate source records.
    duplicate_columns = [
        "product_name",
        "product_price",
        "rate",
        "review",
        "summary",
        "sentiment"
    ]

    working = working.drop_duplicates(
        subset=duplicate_columns,
        keep="first"
    ).copy()

    duplicates_removed = (
        original_count - len(working)
    )

    # Validate ratings.
    working["rate"] = pd.to_numeric(
        working["rate"],
        errors="coerce"
    )

    valid_rating = (
        working["rate"].between(1, 5)
        & working["rate"].mod(1).eq(0)
    ).fillna(False)

    invalid_ratings = int(
        (~valid_rating).sum()
    )

    working = working[valid_rating].copy()

    # Keep records with usable feedback
    # in at least one source text field.
    review_text = (
        working["review"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    summary_text = (
        working["summary"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    valid_feedback = (
        review_text.ne("")
        | summary_text.ne("")
    )

    empty_feedback = int(
        (~valid_feedback).sum()
    )

    working = working[
        valid_feedback
    ].copy()

    # Validate product names.
    product_names = (
        working["product_name"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    valid_product = product_names.ne("")

    missing_products = int(
        (~valid_product).sum()
    )

    working = working[
        valid_product
    ].copy()

    quality_report = {
        "electronics_candidates": original_count,
        "exact_duplicates_removed": duplicates_removed,
        "invalid_ratings_removed": invalid_ratings,
        "empty_feedback_removed": empty_feedback,
        "missing_products_removed": missing_products,
        "eligible_electronics_reviews": len(working)
    }

    print("\nREVIEW VALIDATION SUMMARY")
    print("-" * 60)

    for key, value in quality_report.items():

        print(
            key.replace("_", " ").title(),
            ":",
            f"{value:,}"
        )

    return working, quality_report


# ==================================================
# 7. PROPORTIONAL CATEGORY SAMPLING
# ==================================================

def sample_reviews(data):

    if data.empty:

        raise ValueError(
            "No eligible electronics reviews found."
        )

    actual_target = min(
        TARGET_REVIEWS,
        len(data)
    )

    if len(data) <= TARGET_REVIEWS:

        print(
            "\nAll eligible reviews will be retained."
        )

        return data.sample(
            frac=1,
            random_state=RANDOM_SEED
        ).reset_index(drop=True)

    category_counts = (
        data["category"]
        .value_counts()
        .sort_index()
    )

    # Calculate proportional allocation.
    exact_allocation = (
        category_counts
        / len(data)
        * actual_target
    )

    allocation = np.floor(
        exact_allocation
    ).astype(int)

    remaining = (
        actual_target - int(allocation.sum())
    )

    # Largest remainder method.
    fractions = (
        exact_allocation - allocation
    ).sort_values(
        ascending=False,
        kind="stable"
    )

    for category in fractions.index[:remaining]:

        allocation.loc[category] += 1

    sampled_groups = []

    print("\nCATEGORY SAMPLING")
    print("-" * 60)

    for category, sample_size in allocation.items():

        category_data = data[
            data["category"] == category
        ]

        if sample_size == 0:

            continue

        sampled = category_data.sample(
            n=int(sample_size),
            random_state=RANDOM_SEED,
            replace=False
        )

        sampled_groups.append(sampled)

        print(
            f"{category}: "
            f"{len(sampled):,} / "
            f"{len(category_data):,}"
        )

    final_sample = pd.concat(
        sampled_groups,
        ignore_index=True
    )

    final_sample = final_sample.sample(
        frac=1,
        random_state=RANDOM_SEED
    ).reset_index(drop=True)

    if len(final_sample) != actual_target:

        raise RuntimeError(
            "Sampling count does not match target."
        )

    if not final_sample[
        "source_row_number"
    ].is_unique:

        raise RuntimeError(
            "Repeated source rows found in sample."
        )

    return final_sample


# ==================================================
# 8. CATEGORY DISTRIBUTION REPORT
# ==================================================

def generate_category_report(eligible, sampled):

    eligible_counts = (
        eligible["category"].value_counts()
    )

    sampled_counts = (
        sampled["category"].value_counts()
    )

    report = pd.DataFrame({
        "eligible_reviews": eligible_counts,
        "sampled_reviews": sampled_counts
    }).fillna(0).astype(int)

    report.index.name = "category"

    report = report.reset_index()

    report["eligible_percentage"] = (
        report["eligible_reviews"]
        / len(eligible)
        * 100
    ).round(2)

    report["sampled_percentage"] = (
        report["sampled_reviews"]
        / len(sampled)
        * 100
    ).round(2)

    report = report.sort_values(
        "sampled_reviews",
        ascending=False
    )

    report.to_csv(
        CATEGORY_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    return report


# ==================================================
# 9. GENERATE SAMPLING REPORT
# ==================================================

def generate_report(
    original,
    electronics,
    eligible,
    sampled,
    quality_report
):

    report = {
        "platform": "Flipkart",
        "original_reviews": len(original),
        "electronics_candidates": len(electronics),
        "unclassified_or_excluded_reviews": (
            len(original) - len(electronics)
        ),
        "eligible_reviews": len(eligible),
        "target_reviews": TARGET_REVIEWS,
        "sampled_reviews": len(sampled),
        "target_achieved": (
            len(sampled) == TARGET_REVIEWS
        ),
        "target_shortfall": (
            TARGET_REVIEWS - len(sampled)
        ),
        "random_seed": RANDOM_SEED,
        "sampling_method": (
            "Proportional stratified random sampling "
            "without replacement by inferred category"
        ),
        "category_method": (
            "Keyword-based product-name classification"
        ),
        "sampled_categories": int(
            sampled["category"].nunique()
        ),
        "unique_product_names": int(
            sampled["product_name"].nunique()
        ),
        "category_distribution": {
            str(category): int(count)
            for category, count
            in sampled["category"]
            .value_counts().items()
        },
        "validation": quality_report,
        "limitations": [
            "Categories are inferred, not source labels.",
            "Keyword classification requires manual review.",
            "Sample represents eligible collected records, "
            "not the entire Flipkart marketplace.",
            "Identical source records may represent "
            "different customers because customer IDs "
            "are unavailable."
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
# 10. MAIN WORKFLOW
# ==================================================

def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("FLIPKART ELECTRONICS REVIEW SAMPLING")
    print("=" * 65)

    original = load_dataset()

    print("\nSTEP 1: Electronics Classification")

    electronics = select_electronics(
        original
    )

    print("\nSTEP 2: Review Validation")

    eligible, quality_report = validate_reviews(
        electronics
    )

    print("\nSTEP 3: Proportional Sampling")

    sampled = sample_reviews(
        eligible
    )

    print("\nSTEP 4: Exporting Datasets")

    eligible.to_csv(
        ELECTRONICS_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    sampled.to_csv(
        SAMPLE_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    category_report = generate_category_report(
        eligible,
        sampled
    )

    report = generate_report(
        original,
        electronics,
        eligible,
        sampled,
        quality_report
    )

    print("\n" + "=" * 65)
    print("FINAL FLIPKART SAMPLING SUMMARY")
    print("=" * 65)

    print(
        "Original Reviews:",
        f"{report['original_reviews']:,}"
    )

    print(
        "Electronics Candidates:",
        f"{report['electronics_candidates']:,}"
    )

    print(
        "Eligible Reviews:",
        f"{report['eligible_reviews']:,}"
    )

    print(
        "Target Reviews:",
        f"{TARGET_REVIEWS:,}"
    )

    print(
        "Sampled Reviews:",
        f"{len(sampled):,}"
    )

    print(
        "Categories:",
        report["sampled_categories"]
    )

    print(
        "Unique Product Names:",
        f"{report['unique_product_names']:,}"
    )

    print(
        "Target Achieved:",
        report["target_achieved"]
    )

    print("\nCATEGORY DISTRIBUTION")

    print(
        category_report.to_string(index=False)
    )

    print("\nSAMPLED RATING DISTRIBUTION")

    print(
        sampled["rate"]
        .value_counts()
        .sort_index()
        .to_string()
    )

    print("\nPRODUCT CLASSIFICATION PREVIEW")

    print(
        sampled[
            ["product_name", "category", "rate"]
        ].head(15).to_string(index=False)
    )

    print("\nGENERATED FILES")

    print(ELECTRONICS_FILE)
    print(SAMPLE_FILE)
    print(REPORT_FILE)
    print(CATEGORY_FILE)
    print(UNCLASSIFIED_FILE)

    if not report["target_achieved"]:

        print(
            "\nWARNING: Insufficient eligible reviews "
            "for the 20,000 target."
        )

    print("\n" + "=" * 65)
    print("FLIPKART REVIEW SAMPLING COMPLETED")
    print("=" * 65)

    print("Original dataset unchanged.")


if __name__ == "__main__":
    main()
