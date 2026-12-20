"""Run the configured review pipeline in memory without exporting datasets."""

from datetime import datetime, timezone
from time import perf_counter

from services.exceptions import (
    DatasetError, EmptyDataError, ReviewNexusError, ServiceError, ValidationError,
)
from services.logger_service import get_logger
from .etl_config import get_expected_columns
from .extract_service import calculate_checksum, extract_combined_data, get_source_information
from .missing_value_service import handle_missing_values
from .duplicate_service import handle_duplicates
from .text_cleaning_service import handle_text_cleaning
from .type_validation_service import handle_type_validation
from .category_service import handle_category_normalization
from .brand_service import handle_brand_normalization
from .quality_control_service import handle_quality_control

logger = get_logger("ETL.Pipeline")


def _verify_sources(sources):
    hashes = {}
    for name, info in sources.items():
        digest = calculate_checksum(info["file_path"])
        if digest != info["expected_checksum"]:
            raise DatasetError(f"Source checksum mismatch for {name}.")
        hashes[name] = digest
    return hashes


def _reconcile(raw, accepted, rejected):
    if accepted.empty:
        raise EmptyDataError("Quality control returned no accepted reviews.")
    columns = get_expected_columns()
    if (list(accepted) != columns or
            list(rejected) != columns + ["rejection_reasons", "rejection_status"]):
        raise ValidationError("Unexpected pipeline output schema.")
    if rejected["rejection_reasons"].fillna("").str.strip().eq("").any():
        raise ValidationError("Missing rejection reason.")

    ids = raw["review_id"]
    rejected_ids = set(rejected["review_id"])
    if (ids.isna().any() or not ids.is_unique or
            len(raw) != len(accepted) + len(rejected) or
            set(ids) != set(accepted["review_id"]) | rejected_ids):
        raise ValidationError("Review ID reconciliation failed.")
    return raw.loc[ids.isin(rejected_ids)].copy()


def run_etl_pipeline():
    """Return QC outputs, original rejected rows, stage audits and aggregate summary."""
    started = perf_counter()
    durations = {}
    audits = {}
    stage = "source_verification"
    try:
        sources = {name: get_source_information(name)
                   for name in ("amazon", "flipkart", "combined")}
        before = _verify_sources(sources)
        stage = "extraction"
        tick = perf_counter()
        raw, audits[stage] = extract_combined_data()
        durations[stage] = perf_counter() - tick
        data = raw
        for stage, transform in (
            ("missing_values", handle_missing_values),
            ("duplicates", handle_duplicates),
            ("text_cleaning", handle_text_cleaning),
            ("type_validation", handle_type_validation),
            ("category_normalization", handle_category_normalization),
            ("brand_normalization", handle_brand_normalization),
        ):
            tick = perf_counter()
            audit = transform(data)
            durations[stage] = perf_counter() - tick
            data = audit.pop("data")
            audits[stage] = audit

        stage = "quality_control"
        tick = perf_counter()
        qc = handle_quality_control(data)
        durations[stage] = perf_counter() - tick
        del data
        accepted = qc.pop("accepted_data")
        rejected = qc.pop("rejected_data")
        audits[stage] = qc

        stage = "reconciliation"
        original = _reconcile(raw, accepted, rejected)
        stage = "source_recheck"
        after = _verify_sources(sources)
        summary = {
            **qc["summary"],
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "input_records": len(raw),
            "accepted_records": len(accepted),
            "rejected_records": len(rejected),
            "platforms": qc["platform_summary"].to_dict("records"),
            "duplicate_candidates": len(audits["duplicates"]["candidates"]),
            "source_to_output_reconciliation": True,
            "original_rejected_records_preserved": True,
            "sha256_before": before,
            "sha256_after": after,
            "stage_seconds": durations,
            "total_seconds": perf_counter() - started,
        }
        logger.info("Pipeline reconciled %s reviews in %.3f seconds.",
                    len(raw), summary["total_seconds"])
        return {
            "accepted_data": accepted,
            "rejected_data": rejected,
            "original_rejected_data": original,
            "audits": audits,
            "summary": summary,
        }
    except Exception as exc:
        logger.error("Pipeline stopped during %s (%s).", stage, type(exc).__name__)
        if isinstance(exc, ReviewNexusError):
            raise
        raise ServiceError(f"Pipeline failed during {stage}.") from exc
