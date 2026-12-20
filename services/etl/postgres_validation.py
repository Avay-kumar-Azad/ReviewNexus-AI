"""Offline staging contract. No database connection or implicit conversions."""

from decimal import Decimal

import pandas as pd

from services.exceptions import ValidationError
from .etl_config import load_etl_config
from .type_validation_service import VALIDATION_RULES, BIGINT_MAX, INTEGER_MAX

LIMITS = dict(review_id=64, platform=16, product_id=64, product_asin=10,
              brand=256, category=128, source_category=256, customer_id=128,
              store=256, sentiment=16, sentiment_label_source=32)
TYPES = {
    "review_date": "DATE", "review_timestamp": "BIGINT", "helpful_votes": "INTEGER",
    "rating": "SMALLINT", "product_rating_count": "BIGINT", "metadata_matched": "BOOLEAN",
    "verified_purchase": "BOOLEAN", "product_price": "NUMERIC(30,18)",
    "product_average_rating": "NUMERIC(30,18)",
}
NULL = r"\N"


def staging_schema():
    config = load_etl_config()
    extras = ["sentiment", "sentiment_label_source"]
    required = config["required_fields"] + extras
    return {
        col: {"type": TYPES.get(col, f"VARCHAR({LIMITS[col]})" if col in LIMITS else "TEXT"),
              "nullable": col not in required, "primary_key": col == "review_id"}
        for col in config["expected_columns"] + extras
    }


def _require(condition, field):
    if not condition:
        raise ValidationError(f"Staging validation failed for {field}.")


def validate_staging(data):
    schema = staging_schema()
    cfg = load_etl_config()
    _require(isinstance(data, pd.DataFrame) and not data.empty and list(data) == list(schema),
             "nonempty ordered schema")
    lengths = {}
    for col, spec in schema.items():
        values = data[col]
        _require(spec["nullable"] or not values.isna().any(), col)
        if col in VALIDATION_RULES:
            _require(str(values.dtype) == VALIDATION_RULES[col][1], col)
            continue
        present = values.dropna()
        _require(all(isinstance(v, str) and v.strip() and v != NULL and "\x00" not in v
                     for v in present), col)
        try:
            lengths[col] = max((len(v) for v in present), default=0)
            max_bytes = max((len(v.encode("utf-8")) for v in present), default=0)
        except UnicodeError as exc:
            raise ValidationError(f"Invalid UTF-8 in {col}.") from exc
        _require(max_bytes < 2**30 - 4 and lengths[col] <= LIMITS.get(col, 2**30), col)

    _require(data.review_id.is_unique, "review_id")
    _require(data.platform.isin(cfg["supported_platforms"]).all(), "platform")
    amazon = data.platform.eq("Amazon")
    for field in ["product_id", "product_asin"]:
        _require(data.loc[amazon, field].str.fullmatch("[A-Z0-9]{10}", na=False).all(), field)
    _require(data.loc[~amazon, "product_id"].str.fullmatch("FKP_[A-F0-9]{24}", na=False).all()
             and data.loc[~amazon, "product_asin"].isna().all(), "Flipkart identifiers")
    for field, maximum in [("helpful_votes", INTEGER_MAX), ("product_rating_count", BIGINT_MAX),
                           ("review_timestamp", BIGINT_MAX)]:
        _require(data[field].dropna().between(0, maximum).all(), field)
    for field, low, high in [("product_price", 0, Decimal("999999999999.99")),
                             ("product_average_rating", 1, 5)]:
        for value in data[field].dropna().unique():
            number = Decimal(str(value))
            _require(number.is_finite() and low <= number <= high
                     and number.as_tuple().exponent >= -18, field)
    dates = data.review_date.dropna()
    now = pd.Timestamp.now(tz="UTC")
    _require(dates.eq(dates.dt.normalize()).all() and dates.le(now.tz_localize(None)).all(),
             "review_date")
    timestamps = pd.to_datetime(data.review_timestamp.dropna(), unit="ms", utc=True, errors="coerce")
    _require(timestamps.notna().all() and timestamps.le(now).all(), "review_timestamp")
    mapping = {n: label for label in ("Positive", "Neutral", "Negative")
               for n in cfg["sentiment"][label.lower() + "_ratings"]}
    _require(data.rating.isin(range(1, 6)).all() and data.rating.map(mapping).eq(data.sentiment).all()
             and data.sentiment_label_source.eq("rating_based").all(), "rating and sentiment")

    counts = data.groupby(["platform", "product_id"])[["brand", "category"]].nunique()
    conflicts = counts.loc[counts.gt(1).any(axis=1)].reset_index()
    return {"compatible": True, "rows": len(data), "max_characters": lengths,
            "brand_conflicts": int(counts.brand.gt(1).sum()),
            "category_conflicts": int(counts.category.gt(1).sum()),
            "conflicting_products": len(conflicts)}, conflicts
