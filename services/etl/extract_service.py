
"""
ReviewNexus AI
Day 5 - Reusable Data Extraction Service

Extract and verify standardized Amazon,
Flipkart and combined staging datasets.
"""

import hashlib
import json
import time

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from services.etl.etl_config import (
    load_etl_config,
    get_etl_path,
    get_expected_columns
)

from services.logger_service import get_logger

from services.exceptions import (
    DatasetError,
    ValidationError,
    EmptyDataError
)


logger = get_logger("ETL.Extraction")


# ==================================================
# 1. SOURCE CONFIGURATION
# ==================================================

SUPPORTED_SOURCES = {
    "amazon": {
        "path_key": "amazon_source",
        "platform": "Amazon"
    },
    "flipkart": {
        "path_key": "flipkart_source",
        "platform": "Flipkart"
    },
    "combined": {
        "path_key": "combined_source",
        "platform": None
    }
}


# ==================================================
# 2. CHECKSUM VERIFICATION
# ==================================================

def calculate_checksum(file_path):

    path = Path(file_path)

    if not path.is_file():

        raise DatasetError(
            "Required source file is missing."
        )

    sha256 = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            sha256.update(block)

    return sha256.hexdigest()


# ==================================================
# 3. JSON DOCUMENT LOADER
# ==================================================

def load_json(file_path):

    path = Path(file_path)

    if not path.is_file():

        raise DatasetError(
            "Required dataset documentation is missing."
        )

    try:

        with path.open(
            "r", encoding="utf-8"
        ) as file:

            return json.load(file)

    except (OSError, json.JSONDecodeError) as error:

        raise DatasetError(
            "Unable to read dataset documentation."
        ) from error


# ==================================================
# 4. SOURCE INFORMATION
# ==================================================

def get_source_information(source):

    source = str(source).strip().lower()

    if source not in SUPPORTED_SOURCES:

        raise ValidationError(
            "Unsupported extraction source."
        )

    configuration = SUPPORTED_SOURCES[source]

    file_path = get_etl_path(
        configuration["path_key"]
    )

    if source == "combined":

        report = load_json(
            get_etl_path("integration_report")
        )

        return {
            "source": source,
            "file_path": file_path,
            "platform": None,
            "expected_rows": report["combined_reviews"],
            "expected_checksum": report["sha256"]
        }

    manifest = load_json(
        get_etl_path("dataset_manifest")
    )

    platform = configuration["platform"]

    information = next(
        (
            item
            for item in manifest["datasets"]
            if item["platform"] == platform
        ),
        None
    )

    if information is None:

        raise DatasetError(
            "Source information is missing from manifest."
        )

    return {
        "source": source,
        "file_path": file_path,
        "platform": platform,
        "expected_rows": information["actual_reviews"],
        "expected_checksum": information["sha256"]
    }


# ==================================================
# 5. MISSING VALUE DETECTION
# ==================================================

def missing_mask(series):

    return (
        series.isna()
        | series.astype("string")
        .str.strip()
        .eq("")
        .fillna(False)
    )


# ==================================================
# 6. STRUCTURAL DATA VALIDATION
# ==================================================

def validate_extracted_data(data, information):

    if not isinstance(data, pd.DataFrame):

        raise ValidationError(
            "Extracted data must be a DataFrame."
        )

    if data.empty:

        raise EmptyDataError(
            "Extracted dataset contains no records."
        )

    expected_columns = get_expected_columns()

    if data.columns.tolist() != expected_columns:

        raise ValidationError(
            "Extracted dataset schema is invalid."
        )

    if len(data) != information["expected_rows"]:

        raise ValidationError(
            "Extracted dataset row count mismatch."
        )

    if missing_mask(data["review_id"]).any():

        raise ValidationError(
            "Missing review identifiers detected."
        )

    if not data["review_id"].is_unique:

        raise ValidationError(
            "Duplicate review identifiers detected."
        )

    expected_platform = information["platform"]

    if expected_platform is not None:

        valid_platform = (
            data["platform"]
            .eq(expected_platform)
            .fillna(False)
            .all()
        )

    else:

        valid_platform = (
            data["platform"].notna().all()
            and set(data["platform"])
            == {"Amazon", "Flipkart"}
        )

    if not valid_platform:

        raise ValidationError(
            "Invalid source platform values."
        )

    return True


# ==================================================
# 7. EXTRACTION REPORT
# ==================================================

def generate_extraction_report(
    data,
    information,
    elapsed_seconds,
    verified_checksum
):

    return {
        "source": information["source"],

        "extracted_at_utc": (
            datetime.now(timezone.utc).isoformat()
        ),

        "total_records": len(data),

        "total_columns": len(data.columns),

        "expected_records": (
            information["expected_rows"]
        ),

        "schema_valid": True,

        "checksum_verified": True,

        "sha256": verified_checksum,

        "unique_review_ids": int(
            data["review_id"].nunique()
        ),

        "duplicate_review_ids": int(
            data["review_id"].duplicated().sum()
        ),

        "platform_distribution": {
            str(platform): int(count)
            for platform, count
            in data["platform"]
            .value_counts().items()
        },

        "missing_values": {
            column: int(
                missing_mask(data[column]).sum()
            )
            for column in data.columns
        },

        "file_size_mb": round(
            information["file_path"].stat().st_size
            / (1024 * 1024),
            2
        ),

        "execution_seconds": round(
            elapsed_seconds, 3
        ),

        "source_dataset_unchanged": True,

        "transformation_completed": False
    }


# ==================================================
# 8. MAIN EXTRACTION ENGINE
# ==================================================

def extract_dataset(source="combined"):

    start_time = time.perf_counter()

    information = get_source_information(source)

    path = information["file_path"]

    logger.info(
        "Starting extraction: %s",
        information["source"]
    )

    config = load_etl_config()

    encoding = config["processing"]["encoding"]

    try:

        initial_checksum = calculate_checksum(path)

        if initial_checksum != (
            information["expected_checksum"]
        ):

            raise ValidationError(
                "Source dataset checksum mismatch."
            )

        # Preserve all source columns as strings.
        # Numeric conversion belongs to transformation.

        data = pd.read_csv(
            path,
            encoding=encoding,
            dtype="string",
            low_memory=False,
            keep_default_na=False,
            na_values=[""]
        )

        validate_extracted_data(
            data,
            information
        )

        final_checksum = calculate_checksum(path)

        if initial_checksum != final_checksum:

            raise ValidationError(
                "Source dataset changed during extraction."
            )

        elapsed = (
            time.perf_counter() - start_time
        )

        report = generate_extraction_report(
            data,
            information,
            elapsed,
            final_checksum
        )

        logger.info(
            "Extraction completed: %s | Rows: %s",
            information["source"],
            len(data)
        )

        return data, report

    except (
        DatasetError,
        ValidationError
    ):

        logger.error(
            "Extraction validation failed: %s",
            information["source"]
        )

        raise

    except Exception as error:

        logger.error(
            "Extraction failed: %s | Error type: %s",
            information["source"],
            type(error).__name__
        )

        raise DatasetError(
            "Unable to extract source dataset."
        ) from error


# ==================================================
# 9. PLATFORM EXTRACTION FUNCTIONS
# ==================================================

def extract_amazon_data():

    return extract_dataset("amazon")


def extract_flipkart_data():

    return extract_dataset("flipkart")


def extract_combined_data():

    return extract_dataset("combined")


# ==================================================
# 10. COMPLETE EXTRACTION WORKFLOW
# ==================================================

def extract_all_datasets():

    reports = {}

    for source in SUPPORTED_SOURCES:

        data, report = extract_dataset(source)

        reports[source] = report

        del data

    expected_total = (
        reports["amazon"]["total_records"]
        + reports["flipkart"]["total_records"]
    )

    if reports["combined"]["total_records"] != (
        expected_total
    ):

        raise ValidationError(
            "Combined extraction row count mismatch."
        )

    expected_distribution = {
        "Amazon": reports["amazon"]["total_records"],
        "Flipkart": reports["flipkart"]["total_records"]
    }

    if reports["combined"]["platform_distribution"] != (
        expected_distribution
    ):

        raise ValidationError(
            "Combined platform distribution mismatch."
        )

    return reports
