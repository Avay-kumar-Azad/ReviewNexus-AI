"""Contract tests for rating proxies and independent source comparisons."""

import pandas as pd
import pytest

from services.etl.etl_config import get_expected_columns
from services.etl.sentiment_labeling_service import (
    compare_flipkart, label_sentiment, sentiment_reports,
)
from services.exceptions import EmptyDataError, ValidationError


@pytest.fixture
def accepted():
    frame = pd.DataFrame("", index=[8, 1, 7, 5, 3], columns=get_expected_columns())
    frame["review_id"] = list("abcde")
    frame["rating"] = pd.array([1, 2, 3, 4, 5], dtype="Int64")
    frame["platform"] = ["Amazon"] + ["Flipkart"] * 4
    frame["brand"] = [None, " ", "A", "B", "A"]
    frame["category"] = ["Laptops"] * 2 + ["Speakers"] * 3
    return frame


def test_labels_schema_order_and_input(accepted):
    original = accepted.copy()
    result = label_sentiment(accepted)
    pd.testing.assert_frame_equal(original, accepted)
    pd.testing.assert_frame_equal(original, result.iloc[:, :22])
    assert result.shape == (5, 24)
    assert result.sentiment.tolist() == ["Negative", "Negative", "Neutral", "Positive", "Positive"]
    assert result.sentiment_label_source.eq("rating_based").all()
    result.iloc[0, 0] = "changed"
    pd.testing.assert_frame_equal(original, accepted)


@pytest.mark.parametrize("value", [None, pd.NA, float("nan"), -1, 0, 6, 2.5,
                                   float("inf"), True, "bad", "5"])
def test_invalid_rating(accepted, value):
    accepted["rating"] = [1, 2, 3, 4, value]
    with pytest.raises(ValidationError):
        label_sentiment(accepted)


def test_empty(accepted):
    with pytest.raises(EmptyDataError):
        label_sentiment(accepted.iloc[:0])


def test_quarantine_schema(accepted):
    with pytest.raises(ValidationError):
        label_sentiment(accepted.assign(rejection_reasons="invalid", rejection_status="Quarantined"))


def test_duplicate_ids(accepted):
    with pytest.raises(ValidationError):
        label_sentiment(accepted.assign(review_id="duplicate"))


def test_statistics(accepted):
    enriched = label_sentiment(accepted)
    stats, reports = sentiment_reports(enriched)
    assert stats["satisfaction_pct"] == 40
    assert stats["average_rating"] == 3
    assert reports["sentiment_distribution"].percentage.tolist() == [40, 20, 40]
    for key in ("category", "platform", "brand", "rating"):
        table = reports[key + "_sentiment_summary" if key != "rating"
                        else "rating_sentiment_distribution"]
        assert table.reviews.sum() == 5
        assert (
            table.filter(regex="_count$").sum(axis=1).eq(table.reviews).all()
        )
    brands = reports["brand_sentiment_summary"].set_index("brand")
    assert brands.at["[Missing brand]", "reviews"] == 2
    assert reports["platform_sentiment_summary"].set_index("platform").at[
        "Flipkart", "satisfaction_pct"] == 50
    assert reports["category_sentiment_summary"].set_index("category").at[
        "Speakers", "positive_count"] == 2
    with pytest.raises(ValidationError):
        sentiment_reports(enriched.assign(sentiment="unknown"))


def test_comparison_uses_ids_and_preserves_source(accepted):
    source = pd.DataFrame({"review_id": list("dcab"),
                           "source_sentiment": ["unknown", "negative", "positive", " NEGATIVE "]})
    original = source.copy()
    data = label_sentiment(accepted)
    summary, reports = compare_flipkart(data, source)
    pd.testing.assert_frame_equal(source, original)
    assert "source_sentiment" not in data
    audit = reports["flipkart_source_sentiment_comparison"]
    assert audit.review_id.tolist() == list("bcde")
    assert audit.source_sentiment.iloc[0] == " NEGATIVE "
    assert audit.status.tolist() == ["agree", "disagree", "unsupported", "unavailable"]
    assert summary == dict(agree=1, disagree=1, comparable=2, agreement_pct=50,
                           unavailable=1, unsupported=1, accepted=4)
    matrix = reports["flipkart_sentiment_comparison_matrix"].set_index("rating_based")
    assert matrix.at["Neutral", "Negative"] == 1
    assert matrix.at["Negative", "Negative"] == 1
    assert len(reports["flipkart_source_label_exceptions"]) == 2


def test_unavailable_labels(accepted):
    source = pd.DataFrame({"review_id": list("bcde"), "source_sentiment": [" ", None, "", "other"]})
    summary, _ = compare_flipkart(label_sentiment(accepted), source)
    assert summary["agreement_pct"] is None
    assert summary["unavailable"] == 3
    assert summary["unsupported"] == 1


def test_duplicate_sidecar(accepted):
    source = pd.DataFrame({"review_id": ["b", "b"], "source_sentiment": ["Positive"] * 2})
    with pytest.raises(ValidationError):
        compare_flipkart(label_sentiment(accepted), source)
