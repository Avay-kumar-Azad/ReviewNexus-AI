"""Offline staging, CSV and reconciliation checks using synthetic fixtures."""

from uuid import uuid4

import pandas as pd
import pytest

from services.etl import final_datasets as final
from services.etl.postgres_validation import staging_schema, validate_staging, NULL
from services.etl.type_validation_service import VALIDATION_RULES
from services.exceptions import ValidationError


@pytest.fixture
def data():
    frame = pd.DataFrame(pd.NA, index=[2, 7], columns=list(staging_schema()), dtype="string")
    for key, value in {
        "review_id": ["001", "002"], "platform": ["Amazon", "Flipkart"],
        "product_id": ["B000000001", "FKP_" + "A" * 24],
        "product_asin": ["B000000001", pd.NA], "product_name": ["NA", "NULL"],
        "category": "Speakers", "review_text": 'Ω,\n"✓"', "sentiment": "Positive",
        "sentiment_label_source": "rating_based",
    }.items():
        frame[key] = pd.array([value] * 2 if isinstance(value, str) else value, dtype="string")
    for col, (_, dtype) in VALIDATION_RULES.items():
        frame[col] = pd.Series(index=frame.index, dtype=dtype)
    frame["rating"] = pd.array([4, 5], dtype="Int64")
    frame.loc[2, "review_date"] = pd.Timestamp("2020-01-01")
    frame.loc[2, "verified_purchase"] = False
    frame.loc[2, "product_price"] = 12.345678901234567
    return frame


@pytest.fixture
def scratch():
    path = final.get_etl_path("reports") / ("test-" + uuid4().hex)
    path.mkdir(parents=True)
    yield path
    for child in path.iterdir():
        child.unlink()
    path.rmdir()


def test_nullable_staging(data):
    before = data.copy()
    report, conflicts = validate_staging(data)
    assert report["compatible"] and conflicts.empty
    pd.testing.assert_frame_equal(data, before)


@pytest.mark.parametrize("field,value", [
    ("review_id", "002"), ("review_id", pd.NA), ("review_id", "x" * 65),
    ("product_name", " "), ("review_text", "a\x00"), ("brand", NULL),
    ("platform", "unsupported"), ("product_asin", "invalid"), ("product_id", "x"),
    ("rating", 3), ("sentiment", "Negative"), ("sentiment_label_source", "ml"),
    ("helpful_votes", 2**31), ("product_rating_count", -1), ("review_timestamp", 2**62),
    ("review_date", pd.Timestamp("2021-01-01 02:00")), ("product_price", 1e-20),
    ("product_price", 1e12), ("product_average_rating", 5.1),
])
def test_reject_incompatible_values(data, field, value):
    data.loc[2, field] = value
    with pytest.raises(ValidationError):
        validate_staging(data)


def test_encoding_and_boolean(data):
    data["store"] = pd.Series(["\ud800", None], index=data.index, dtype=object)
    with pytest.raises(ValidationError):
        validate_staging(data)
    with pytest.raises(ValidationError):
        validate_staging(data.assign(store="valid", verified_purchase="yes"))


def test_empty_or_wrong_schema(data):
    for bad in (data.iloc[:0], data.drop(columns="store"), data[data.columns[::-1]]):
        with pytest.raises(ValidationError):
            validate_staging(bad)


def test_conflicts(data):
    copy = data.iloc[:1].assign(review_id="003", brand="Y", category="Other Electronics")
    data.loc[2, "brand"] = "X"
    report, conflicts = validate_staging(pd.concat([data, copy], ignore_index=True))
    assert report["brand_conflicts"] == report["category_conflicts"] == len(conflicts) == 1


def test_export_roundtrip_and_tampering(data, scratch):
    path = scratch / "temp.csv"
    meta = final.stage_csv(data, scratch / "final.csv", path)
    final.verify_hash(path, meta["sha256"])
    pd.testing.assert_frame_equal(final.load_export(path, meta["types"]), data.reset_index(drop=True))
    path.write_bytes(b"changed")
    with pytest.raises(ValidationError):
        final.verify_hash(path, meta["sha256"])
    with pytest.raises(ValidationError):
        final.stage_csv(data.iloc[:0], path, path)


def test_reconciliation(data):
    frames = dict(amazon=data.iloc[:1], flipkart=data.iloc[1:], combined=data)
    sources = dict(amazon={"001", "003"}, flipkart={"002"}, combined={"001", "002", "003"})
    rejected = data.iloc[:1].assign(review_id="003")
    assert final.reconcile(frames, rejected, sources)["accepted"] == 2
    for bad in (rejected.iloc[:0], data.iloc[:1], pd.concat([rejected, rejected])):
        with pytest.raises(ValidationError):
            final.reconcile(frames, bad, sources)
    with pytest.raises(ValidationError):
        final.reconcile(dict(frames, amazon=data), rejected, sources)


def test_protected_files(data, scratch, monkeypatch):
    monkeypatch.setattr(final, "get_etl_path", lambda key: scratch)
    result = {"rejected_data": data, "original_rejected_data": data}
    for filename in ("rejected_reviews.csv", "rejected_reviews_original.csv"):
        data.to_csv(scratch / filename, index=False, encoding="utf-8-sig", lineterminator="\r\n")
    final.verify_quarantine(result)
    (scratch / "rejected_reviews_original.csv").write_bytes(b"changed")
    with pytest.raises(ValidationError):
        final.verify_quarantine(result)


@pytest.mark.parametrize("changed", [True, False])
def test_publish_checks_sources_before_replacement(data, scratch, monkeypatch, changed):
    frames = dict(amazon=data.iloc[:1], flipkart=data.iloc[1:], combined=data)
    sources = dict(amazon={"001", "003"}, flipkart={"002"}, combined={"001", "002", "003"})
    pipeline = {"rejected_data": data.iloc[:1].assign(review_id="003")}
    monkeypatch.setattr(final, "get_etl_path", lambda name: scratch)
    monkeypatch.setattr(final, "source_ids", lambda: sources)
    monkeypatch.setattr(final, "verify_quarantine", lambda result: None)
    monkeypatch.setattr(final, "protected_files", lambda: {"source": "verified"})
    target = scratch / final.FILES["combined"]
    target.write_bytes(b"previous")
    if changed:
        with pytest.raises(ValidationError):
            final.publish(frames, {"source": "changed"}, pipeline, scratch)
        assert target.read_bytes() == b"previous"
        assert not list(scratch.glob("*.tmp"))
    else:
        manifest = final.publish(frames, final.protected_files(), pipeline, scratch)
        for name, info in manifest["datasets"].items():
            path = scratch / final.FILES[name]
            final.verify_hash(path, info["sha256"])
            assert final.load_export(path, info["types"]).equals(frames[name].reset_index(drop=True))
