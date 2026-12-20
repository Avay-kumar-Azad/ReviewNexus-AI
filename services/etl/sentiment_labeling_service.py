"""Rating proxies for validated QC output and separate Flipkart agreement audits."""

import pandas as pd

from services.exceptions import ConfigurationError, EmptyDataError, ValidationError
from .etl_config import get_expected_columns, load_etl_config

LABELS = ("Positive", "Neutral", "Negative")


def _check_ids(frame):
    ids = frame["review_id"].astype("string")
    if ids.isna().any() or ids.str.strip().eq("").any() or not ids.is_unique:
        raise ValidationError("Expected unique, nonblank review IDs.")


def label_sentiment(accepted):
    """Enrich only the 22-column accepted_data output from run_etl_pipeline."""
    if not isinstance(accepted, pd.DataFrame) or list(accepted) != get_expected_columns():
        raise ValidationError("Expected the accepted review schema.")
    if accepted.empty:
        raise EmptyDataError("No accepted reviews to label.")
    _check_ids(accepted)
    config = load_etl_config()
    rules = config["sentiment"]
    mapping = {}
    for label in LABELS:
        for score in rules[label.lower() + "_ratings"]:
            if type(score) is not int or score in mapping:
                raise ConfigurationError("Invalid or overlapping sentiment rules.")
            mapping[score] = label
    if set(mapping) != set(range(1, 6)):
        raise ConfigurationError("Sentiment rules must cover ratings 1 through 5.")
    ratings = accepted["rating"]
    if (not (pd.api.types.is_integer_dtype(ratings) or pd.api.types.is_float_dtype(ratings))
            or ratings.isna().any() or not ratings.isin(mapping.keys()).all()):
        raise ValidationError("Expected validated integer ratings from 1 through 5.")
    if not accepted["platform"].isin(config["supported_platforms"]).all():
        raise ValidationError("Unexpected platform.")
    enriched = accepted.copy()
    enriched["sentiment"] = ratings.map(mapping)
    enriched["sentiment_label_source"] = "rating_based"
    return enriched


def _statistics(data, key):
    work = data[["rating", "sentiment"]].copy()
    if key is None:
        work["scope"] = "Combined"
        key = "scope"
    elif key == "brand":
        brands = data.brand.astype("string")
        work[key] = brands.mask(brands.str.strip().eq("")).fillna("[Missing brand]")
    else:
        work[key] = data[key]
    for label in LABELS:
        work[label.lower()] = work.sentiment.eq(label)
    work["satisfied"] = work.rating.isin([4, 5])
    grouped = work.groupby(key, dropna=False, observed=True)
    result = grouped.size().to_frame("reviews")
    result["average_rating"] = grouped.rating.mean().round(4)
    result["satisfaction_pct"] = (100 * grouped.satisfied.mean()).round(4)
    counts = []
    for label in LABELS:
        name = label.lower()
        count = name + "_count"
        counts.append(count)
        result[count] = grouped[name].sum()
        result[name + "_pct"] = (100 * result[count] / result.reviews).round(4)
    if result.reviews.sum() != len(data) or not result[counts].sum(axis=1).eq(result.reviews).all():
        raise ValidationError("Sentiment totals failed reconciliation.")
    result["share_of_accepted_pct"] = (100 * result.reviews / len(data)).round(4)
    return result.reset_index()


def sentiment_reports(data):
    """Return aggregate tables; sentiment percentages use within-group denominators."""
    combined = _statistics(data, None).iloc[0].to_dict()
    distribution = pd.DataFrame([
        {"sentiment": label, "reviews": combined[label.lower() + "_count"],
         "percentage": combined[label.lower() + "_pct"]} for label in LABELS
    ])
    return combined, {
        "sentiment_distribution": distribution,
        "platform_sentiment_summary": _statistics(data, "platform"),
        "category_sentiment_summary": _statistics(data, "category"),
        "brand_sentiment_summary": _statistics(data, "brand"),
        "rating_sentiment_distribution": _statistics(data, "rating"),
    }


def compare_flipkart(data, sidecar):
    """Match only accepted Flipkart IDs, retaining original source strings."""
    if not {"review_id", "source_sentiment"}.issubset(sidecar.columns):
        raise ValidationError("Invalid sentiment sidecar schema.")
    _check_ids(sidecar)
    flipkart = data.loc[data.platform.eq("Flipkart"), ["review_id", "sentiment"]]
    _check_ids(flipkart)
    audit = flipkart.merge(sidecar[["review_id", "source_sentiment"]],
                           how="left", on="review_id", validate="one_to_one")
    source = audit.source_sentiment.astype("string").str.strip().str.lower()
    normalized = source.map({label.lower(): label for label in LABELS})
    audit["normalized_source"] = normalized
    valid = normalized.notna()
    audit["status"] = "unsupported"
    audit.loc[source.fillna("").eq(""), "status"] = "unavailable"
    audit.loc[valid, "status"] = "disagree"
    audit.loc[valid & normalized.eq(audit.sentiment), "status"] = "agree"
    matrix = pd.crosstab(audit.loc[valid, "sentiment"], normalized[valid]).reindex(
        index=list(LABELS), columns=list(LABELS), fill_value=0
    ).rename_axis("rating_based").reset_index()
    counts = audit.status.value_counts()
    summary = {key: int(counts.get(key, 0))
               for key in ("agree", "disagree", "unavailable", "unsupported")}
    comparable = int(valid.sum())
    if (sum(summary.values()) != len(flipkart) or
            matrix[list(LABELS)].to_numpy().sum() != comparable):
        raise ValidationError("Source sentiment comparison failed reconciliation.")
    summary.update(accepted=len(flipkart), comparable=comparable,
                   agreement_pct=round(100 * summary["agree"] / comparable, 4)
                   if comparable else None)
    distribution = audit.groupby("source_sentiment", dropna=False).size().reset_index(name="reviews")
    distribution["percentage"] = (distribution.reviews * 100 / max(len(audit), 1)).round(4)
    return summary, {
        "flipkart_source_sentiment_comparison": audit,
        "flipkart_source_sentiment_distribution": distribution,
        "flipkart_sentiment_comparison_matrix": matrix,
        "flipkart_source_label_exceptions": audit.loc[~valid],
    }
