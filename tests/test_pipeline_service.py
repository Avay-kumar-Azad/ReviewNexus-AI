"""Isolated contract tests for the in-memory ETL workflow."""

import pandas as pd
import pytest

from services.etl import pipeline_service as pipeline
from services.exceptions import DatasetError, EmptyDataError, ServiceError, ValidationError


STAGES = [
    "extract_combined_data", "handle_missing_values", "handle_duplicates",
    "handle_text_cleaning", "handle_type_validation", "handle_category_normalization",
    "handle_brand_normalization", "handle_quality_control",
]


@pytest.fixture
def workflow(monkeypatch):
    raw = pd.DataFrame("", index=range(3), columns=pipeline.get_expected_columns())
    raw["review_id"] = ["a", "b", "c"]
    raw["brand"] = "original"
    events = []
    overrides = {}

    def source(name):
        return {"file_path": name, "expected_checksum": name}

    def extract():
        events.append(STAGES[0])
        return raw, {"checksum_verified": True}

    def transform(name):
        def run(data):
            events.append(name)
            result = {"data": data.assign(brand="normalized"), "audit": name}
            if name == "handle_duplicates":
                result["candidates"] = data.iloc[:2]
            if name == "handle_type_validation":
                result["issues"] = ["issue"]
            return result
        return run

    def quality(data):
        events.append(STAGES[-1])
        return {
            "accepted_data": data.iloc[:2],
            "rejected_data": data.iloc[2:].assign(
                rejection_reasons="Invalid rating", rejection_status="Quarantined"
            ),
            "platform_summary": pd.DataFrame(),
            "summary": {},
            "warning_issues": ["warning"],
            **overrides,
        }

    monkeypatch.setattr(pipeline, "get_source_information", source)
    monkeypatch.setattr(pipeline, "calculate_checksum", lambda path: path)
    monkeypatch.setattr(pipeline, STAGES[0], extract)
    for name in STAGES[1:-1]:
        monkeypatch.setattr(pipeline, name, transform(name))
    monkeypatch.setattr(pipeline, STAGES[-1], quality)
    return raw, events, overrides


def test_order_outputs_and_audits(workflow):
    raw, events, _ = workflow
    result = pipeline.run_etl_pipeline()
    assert events == STAGES
    summary = result["summary"]
    assert len(summary["stage_seconds"]) == 8
    assert min(summary["stage_seconds"].values()) >= 0
    assert summary["source_to_output_reconciliation"]
    assert summary["sha256_before"] == summary["sha256_after"]
    assert (summary["input_records"], summary["accepted_records"],
            summary["rejected_records"]) == (3, 2, 1)
    assert list(result["accepted_data"]) == list(raw)
    assert result["accepted_data"].review_id.tolist() == ["a", "b"]
    assert result["rejected_data"].rejection_reasons.tolist() == ["Invalid rating"]
    assert result["rejected_data"].brand.tolist() == ["normalized"]
    pd.testing.assert_frame_equal(result["original_rejected_data"], raw.iloc[2:])
    assert raw.brand.eq("original").all()
    audits = result["audits"]
    assert len(audits["duplicates"]["candidates"]) == 2
    assert audits["category_normalization"]["audit"] == STAGES[5]
    assert audits["brand_normalization"]["audit"] == STAGES[6]
    assert audits["type_validation"]["issues"] == ["issue"]
    assert audits["quality_control"]["warning_issues"] == ["warning"]
    assert all("data" not in audit for audit in audits.values())


@pytest.mark.parametrize("check", range(1, 7))
def test_integrity_failure(workflow, monkeypatch, check):
    calls = []

    def checksum(path):
        calls.append(path)
        return "changed" if len(calls) == check else path

    monkeypatch.setattr(pipeline, "calculate_checksum", checksum)
    with pytest.raises(DatasetError, match="checksum"):
        pipeline.run_etl_pipeline()
    assert workflow[1] == ([] if check <= 3 else STAGES)


def test_critical_error_stops_pipeline(workflow, monkeypatch):
    def fail(data):
        raise RuntimeError()

    monkeypatch.setattr(pipeline, STAGES[3], fail)
    with pytest.raises(ServiceError, match="text_cleaning"):
        pipeline.run_etl_pipeline()
    assert workflow[1] == STAGES[:3]


@pytest.mark.parametrize("ids", [["a"], ["a", "a"], ["a", "c"], ["a", "x"], ["a", "b", "b"]])
def test_invalid_partition(workflow, ids):
    raw, _, qc = workflow
    qc["accepted_data"] = raw.iloc[:len(ids)].assign(review_id=ids)
    with pytest.raises(ValidationError, match="reconciliation"):
        pipeline.run_etl_pipeline()


def test_empty_accepted(workflow):
    raw, _, qc = workflow
    qc["accepted_data"] = raw.iloc[:0]
    with pytest.raises(EmptyDataError):
        pipeline.run_etl_pipeline()


@pytest.mark.parametrize("key", ["accepted_data", "rejected_data"])
def test_schema_drift(workflow, key):
    raw, _, qc = workflow
    qc[key] = raw.drop(columns="rating")
    with pytest.raises(ValidationError, match="schema"):
        pipeline.run_etl_pipeline()
