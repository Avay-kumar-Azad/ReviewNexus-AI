
"""
ReviewNexus AI
Centralized ETL Configuration Service
"""

import json
from copy import deepcopy
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

CONFIG_FILE = (
    PROJECT_ROOT
    / "configuration"
    / "etl_config.json"
)


def load_etl_config():

    if not CONFIG_FILE.is_file():

        raise FileNotFoundError(
            f"ETL configuration missing: {CONFIG_FILE}"
        )

    with CONFIG_FILE.open(
        "r", encoding="utf-8"
    ) as file:

        config = json.load(file)

    required_sections = [
        "paths",
        "expected_columns",
        "required_fields",
        "supported_platforms",
        "supported_categories",
        "flipkart_unavailable_fields",
        "validation",
        "transformation",
        "sentiment",
        "database",
        "processing",
        "data_governance"
    ]

    for section in required_sections:

        if section not in config:

            raise ValueError(
                f"Missing configuration section: {section}"
            )

    columns = config["expected_columns"]

    if len(columns) != 22 or len(set(columns)) != 22:

        raise ValueError(
            "Expected 22 unique dataset columns."
        )

    if not set(config["required_fields"]).issubset(
        columns
    ):

        raise ValueError(
            "Required fields are not in the schema."
        )

    if not set(
        config["flipkart_unavailable_fields"]
    ).issubset(columns):

        raise ValueError(
            "Invalid unavailable field configuration."
        )

    if set(config["required_fields"]).intersection(
        config["flipkart_unavailable_fields"]
    ):

        raise ValueError(
            "Required fields conflict with source limitations."
        )

    if set(config["supported_platforms"]) != {
        "Amazon", "Flipkart"
    }:

        raise ValueError(
            "Invalid supported platforms."
        )

    return config


def get_etl_path(name):

    config = load_etl_config()

    if name not in config["paths"]:

        raise KeyError(
            f"Unknown ETL path: {name}"
        )

    path = (
        PROJECT_ROOT / config["paths"][name]
    ).resolve()

    if not path.is_relative_to(PROJECT_ROOT):

        raise ValueError(
            "ETL path is outside the project directory."
        )

    return path


def get_expected_columns():

    return list(
        load_etl_config()["expected_columns"]
    )


def get_required_fields():

    return list(
        load_etl_config()["required_fields"]
    )


def get_supported_categories():

    return list(
        load_etl_config()["supported_categories"]
    )


def get_validation_rules():

    return deepcopy(
        load_etl_config()["validation"]
    )


def get_transformation_rules():

    return deepcopy(
        load_etl_config()["transformation"]
    )


def get_database_config():

    return deepcopy(
        load_etl_config()["database"]
    )


def get_data_governance():

    return deepcopy(
        load_etl_config()["data_governance"]
    )
