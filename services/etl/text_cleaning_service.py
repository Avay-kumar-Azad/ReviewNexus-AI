
"""
ReviewNexus AI
Day 5 - Text Cleaning and Normalization Service
"""

import html
import re
import unicodedata

import pandas as pd

from services.etl.etl_config import get_expected_columns
from services.exceptions import ValidationError
from services.logger_service import get_logger


logger = get_logger("ETL.TextCleaning")


TEXT_COLUMNS = [
    "product_name",
    "brand",
    "category",
    "source_category",
    "review_title",
    "review_text",
    "store",
    "product_categories"
]

# Remove common formatting tags only.
# Preserve unknown tags and mathematical expressions.

HTML_TAG_PATTERN = re.compile(
    r"</?(?:br|p|div|span|b|strong|i|em|u|"
    r"ul|ol|li|a|h[1-6]|table|tr|td|th|"
    r"blockquote|font|hr)\b[^>]*>",
    flags=re.IGNORECASE
)

WHITESPACE_PATTERN = re.compile(r"\s+")

# Preserve emoji joiners and multilingual joiners.
# Remove selected invisible formatting characters.

INVISIBLE_CHARACTERS = {
    "\u200b",
    "\ufeff",
    "\u2060",
    "\u00ad"
}


# 1. Validate input dataset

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
            "Invalid text cleaning schema."
        )

    return True


# 2. Clean an individual text value

def clean_text(value):

    if pd.isna(value):
        return pd.NA

    text = str(value)

    # Decode HTML entities.

    text = html.unescape(text)

    # Remove common HTML formatting tags.

    text = HTML_TAG_PATTERN.sub(" ", text)

    # Normalize Unicode without transliteration.

    text = unicodedata.normalize("NFC", text)

    # Remove selected invisible characters.

    text = "".join(
        character
        for character in text
        if character not in INVISIBLE_CHARACTERS
    )

    # Replace control characters with spaces.
    # Preserve meaningful Unicode joiners.

    text = "".join(
        " " if unicodedata.category(character) == "Cc"
        else character
        for character in text
    )

    # Normalize whitespace.

    text = WHITESPACE_PATTERN.sub(
        " ", text
    ).strip()

    if not text:
        return pd.NA

    return text


# 3. Calculate text statistics

def calculate_text_statistics(series):

    text = series.dropna().astype("string")

    lengths = text.str.len()
    words = text.str.split().str.len()

    return {
        "available_values": len(text),
        "missing_values": int(series.isna().sum()),
        "total_characters": int(lengths.sum()),
        "total_words": int(words.sum()),
        "average_characters": (
            round(float(lengths.mean()), 2)
            if len(text) else 0.0
        ),
        "average_words": (
            round(float(words.mean()), 2)
            if len(text) else 0.0
        )
    }


# 4. Detect modified values safely

def get_changed_mask(before, after):

    equal_values = before.eq(after).fillna(False)

    both_missing = (
        before.isna() & after.isna()
    )

    return ~(equal_values | both_missing)


# 5. Complete text cleaning workflow

def handle_text_cleaning(data):

    validate_input(data)

    logger.info(
        "Text cleaning started."
    )

    result = data.copy(deep=True)

    column_reports = []
    changed_records = []

    for column in TEXT_COLUMNS:

        before = result[column].astype("string")

        after = before.map(
            clean_text
        ).astype("string")

        changed = get_changed_mask(
            before, after
        )

        newly_missing = (
            before.notna() & after.isna()
        )

        before_stats = calculate_text_statistics(
            before
        )

        after_stats = calculate_text_statistics(
            after
        )

        column_reports.append({
            "column": column,
            "total_records": len(result),
            "changed_values": int(changed.sum()),
            "unchanged_values": int((~changed).sum()),
            "missing_before":
                before_stats["missing_values"],
            "missing_after":
                after_stats["missing_values"],
            "newly_missing_values":
                int(newly_missing.sum()),
            "characters_before":
                before_stats["total_characters"],
            "characters_after":
                after_stats["total_characters"],
            "words_before":
                before_stats["total_words"],
            "words_after":
                after_stats["total_words"],
            "average_characters_before":
                before_stats["average_characters"],
            "average_characters_after":
                after_stats["average_characters"]
        })

        # Store identifiers and statistics only.
        # Do not duplicate raw review text in reports.

        affected = result.loc[
            changed,
            ["review_id", "platform"]
        ].copy()

        affected["column"] = column

        affected["characters_before"] = (
            before.loc[changed].str.len()
        )

        affected["characters_after"] = (
            after.loc[changed].str.len()
        )

        affected["became_missing"] = (
            newly_missing.loc[changed]
        )

        changed_records.append(affected)

        result[column] = after

    column_report = pd.DataFrame(
        column_reports
    )

    changes = pd.concat(
        changed_records,
        ignore_index=True
    )

    # Identify essential text fields that are missing
    # after cleaning. Do not remove records here.

    required_text_fields = [
        "product_name",
        "review_text"
    ]

    missing_records = []

    for column in required_text_fields:

        mask = result[column].isna()

        affected = result.loc[
            mask,
            ["review_id", "platform"]
        ].copy()

        affected["missing_field"] = column

        affected["recommended_action"] = (
            "Flag for rejection review"
        )

        missing_records.append(affected)

    missing_required = pd.concat(
        missing_records,
        ignore_index=True
    )

    # Verify untouched columns.

    untouched_columns = [
        column
        for column in data.columns
        if column not in TEXT_COLUMNS
    ]

    untouched_preserved = result[
        untouched_columns
    ].equals(
        data[untouched_columns]
    )

    if not untouched_preserved:

        raise ValidationError(
            "Non-text columns were modified."
        )

    if len(result) != len(data):

        raise ValidationError(
            "Unexpected record loss detected."
        )

    if not result["review_id"].equals(
        data["review_id"]
    ):

        raise ValidationError(
            "Review identifiers were modified."
        )

    # Platform-wise review text statistics.

    platform_reports = []

    for platform in ["Amazon", "Flipkart"]:

        mask = result["platform"].eq(
            platform
        ).fillna(False)

        before_stats = calculate_text_statistics(
            data.loc[mask, "review_text"]
        )

        after_stats = calculate_text_statistics(
            result.loc[mask, "review_text"]
        )

        platform_reports.append({
            "platform": platform,
            "total_records": int(mask.sum()),
            "missing_reviews_before":
                before_stats["missing_values"],
            "missing_reviews_after":
                after_stats["missing_values"],
            "average_words_before":
                before_stats["average_words"],
            "average_words_after":
                after_stats["average_words"],
            "average_characters_before":
                before_stats["average_characters"],
            "average_characters_after":
                after_stats["average_characters"]
        })

    platform_report = pd.DataFrame(
        platform_reports
    )

    summary = {
        "input_records": len(data),
        "output_records": len(result),
        "total_columns": len(result.columns),
        "text_columns_processed": len(TEXT_COLUMNS),
        "non_text_columns_preserved":
            len(untouched_columns),
        "total_changed_values": int(
            column_report["changed_values"].sum()
        ),
        "total_changed_records": int(
            changes["review_id"].nunique()
        ),
        "newly_missing_values": int(
            column_report["newly_missing_values"].sum()
        ),
        "required_text_missing_issues":
            len(missing_required),
        "required_text_missing_records": int(
            missing_required["review_id"].nunique()
        ),
        "records_removed": 0,
        "fabricated_values": 0,
        "review_ids_preserved": True,
        "non_text_data_preserved": True,
        "text_cleaning_completed": True,
        "final_transformation_completed": False
    }

    logger.info(
        "Text cleaning completed. "
        "Rows: %s | Changed values: %s",
        len(result),
        summary["total_changed_values"]
    )

    return {
        "data": result,
        "column_report": column_report,
        "changed_records": changes,
        "missing_required": missing_required,
        "platform_report": platform_report,
        "summary": summary
    }
