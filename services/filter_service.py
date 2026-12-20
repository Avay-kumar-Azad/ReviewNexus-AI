
"""
ReviewNexus AI
Reusable Data Filtering Service

Day 3 - Step 3.4
"""

import pandas as pd


# ==========================================
# REQUIRED DATASET COLUMNS
# ==========================================

REQUIRED_COLUMNS = [
    "platform",
    "category",
    "brand",
    "product_name",
    "review_date",
    "rating",
    "sentiment",
    "review_text"
]


# ==========================================
# VALIDATE DATAFRAME
# ==========================================

def validate_filter_data(data):

    if not isinstance(data, pd.DataFrame):

        raise TypeError(
            "Input must be a Pandas DataFrame."
        )

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in data.columns
    ]

    if missing_columns:

        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    return True


# ==========================================
# PREPARE FILTER DATA
# ==========================================

def prepare_filter_data(data):

    validate_filter_data(data)

    prepared = data.copy()

    prepared["review_date"] = pd.to_datetime(
        prepared["review_date"],
        errors="coerce"
    ).dt.normalize()

    prepared["rating"] = pd.to_numeric(
        prepared["rating"],
        errors="coerce"
    )

    return prepared


# ==========================================
# GET UNIQUE FILTER OPTIONS
# ==========================================

def get_filter_options(data, column):

    if column not in data.columns:

        raise ValueError(
            f"Unknown column: {column}"
        )

    return sorted(
        data[column]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )


# ==========================================
# APPLY DASHBOARD FILTERS
# ==========================================

def apply_filters(data, filters):

    filtered = prepare_filter_data(data)

    categorical_columns = [
        "platform",
        "category",
        "brand",
        "product_name",
        "sentiment"
    ]

    for column in categorical_columns:

        selected = filters.get(column)

        if selected is not None:

            filtered = filtered[
                filtered[column].eq(selected)
            ]

    # Date range filter

    start_date = filters.get("start_date")
    end_date = filters.get("end_date")

    if start_date and end_date:

        if pd.Timestamp(start_date) > pd.Timestamp(end_date):

            raise ValueError(
                "Start date cannot exceed end date."
            )

    if start_date:

        filtered = filtered[
            filtered["review_date"] >=
            pd.Timestamp(start_date)
        ]

    if end_date:

        filtered = filtered[
            filtered["review_date"] <=
            pd.Timestamp(end_date)
        ]

    # Customer rating filter

    rating = filters.get("rating")

    if rating is not None:

        filtered = filtered[
            filtered["rating"] == rating
        ]

    # Search filter

    search = str(
        filters.get("search", "")
    ).strip()

    if search:

        search_columns = [
            "product_name",
            "brand",
            "review_text"
        ]

        search_mask = pd.Series(
            False,
            index=filtered.index
        )

        for column in search_columns:

            search_mask = search_mask | (
                filtered[column]
                .astype("string")
                .str.contains(
                    search,
                    case=False,
                    na=False,
                    regex=False
                )
            )

        filtered = filtered[search_mask]

    return filtered.reset_index(drop=True)


# ==========================================
# FILTER SUMMARY
# ==========================================

def get_filter_summary(original, filtered):

    total = len(original)

    matched = len(filtered)

    percentage = (
        matched / total * 100
        if total > 0
        else 0
    )

    return {
        "total_records": total,
        "filtered_records": matched,
        "excluded_records": total - matched,
        "matched_percentage": round(percentage, 2)
    }
