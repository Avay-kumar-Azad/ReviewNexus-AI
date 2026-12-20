"""Local, verified CSV publication for the final Day 5 staging datasets."""

from datetime import datetime, timezone
import json
from uuid import uuid4

import pandas as pd

from services.exceptions import ValidationError
from .etl_config import PROJECT_ROOT, get_etl_path, load_etl_config
from .extract_service import calculate_checksum
from .postgres_validation import NULL, staging_schema, validate_staging
from .sentiment_labeling_service import label_sentiment, sentiment_reports

FILES = {"amazon": "amazon_cleaned.csv", "flipkart": "flipkart_cleaned.csv",
         "combined": "reviewnexus_cleaned.csv"}


def write_json(path, payload):
    temp = path.with_name(f"{uuid4().hex}.tmp")
    try:
        temp.write_text(json.dumps(payload, indent=2, allow_nan=False), encoding="utf-8")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def protected_files():
    paths = [get_etl_path(key) for key in
             ("amazon_source", "flipkart_source", "combined_source", "flipkart_source_sentiment")]
    paths.extend(get_etl_path("rejected_records") / name
                 for name in ("rejected_reviews.csv", "rejected_reviews_original.csv"))
    return {str(p.relative_to(PROJECT_ROOT).as_posix()): calculate_checksum(p) for p in paths}


def verify_hash(path, digest):
    if calculate_checksum(path) != digest:
        raise ValidationError("File checksum mismatch.")


def load_export(path, types):
    """Disable default NA tokens so literal strings such as NA survive."""
    frame = pd.read_csv(path, encoding="utf-8-sig", dtype="string",
                        keep_default_na=False, na_values=[NULL], skip_blank_lines=False)
    if list(frame) != list(types):
        raise ValidationError("CSV schema mismatch.")
    for col, dtype in types.items():
        if dtype == "boolean":
            if not frame[col].dropna().isin(["True", "False"]).all():
                raise ValidationError("Invalid CSV boolean.")
            frame[col] = frame[col].map({"True": True, "False": False})
        elif dtype == "datetime64[ns]":
            frame[col] = pd.to_datetime(frame[col], format="%Y-%m-%d")
        elif dtype == "Float64":
            frame[col] = frame[col].map(float, na_action="ignore")
        frame[col] = frame[col].astype(dtype)
    return frame


def stage_csv(data, path, temp):
    if data.empty:
        raise ValidationError("Refusing to publish an empty dataset.")
    types = data.dtypes.astype(str).to_dict()
    data.to_csv(temp, index=False, encoding="utf-8-sig", na_rep=NULL,
                lineterminator="\r\n", date_format="%Y-%m-%d")
    digest = calculate_checksum(temp)
    restored = load_export(temp, types)
    if not restored.equals(data.reset_index(drop=True)):
        differences = [c for c in types if not restored[c].equals(data[c].reset_index(drop=True))]
        raise ValidationError(f"CSV round trip failed for columns {differences}.")
    verify_hash(temp, digest)
    return {"path": path.relative_to(PROJECT_ROOT).as_posix(), "records": len(data),
            "columns": len(types), "types": types, "bytes": temp.stat().st_size,
            "sha256": digest, "missing": data.isna().sum().to_dict(),
            "sentiment": data.sentiment.value_counts().to_dict()}


def reconcile(frames, rejected, sources):
    combined = frames["combined"]
    accepted = set(combined.review_id)
    excluded = set(rejected.review_id)
    if (len(accepted) != len(combined) or len(excluded) != len(rejected)
            or accepted & excluded or accepted | excluded != sources["combined"]
            or sources["amazon"] & sources["flipkart"]
            or sources["amazon"] | sources["flipkart"] != sources["combined"]):
        raise ValidationError("Source ID partition mismatch.")
    for name in ("amazon", "flipkart"):
        subset = combined.loc[combined.platform.eq(name.title())]
        removed = rejected.loc[rejected.platform.eq(name.title())]
        if (not subset.reset_index(drop=True).equals(frames[name].reset_index(drop=True))
                or set(subset.review_id) | set(removed.review_id) != sources[name]):
            raise ValidationError("Platform reconciliation failed.")
    if not combined.sentiment.isin(["Positive", "Negative", "Neutral"]).all():
        raise ValidationError("Incomplete sentiment coverage.")
    return {"source": len(sources["combined"]), "accepted": len(accepted),
            "rejected": len(excluded), "overlap": 0, "unexplained_loss": 0,
            "unique_ids": True, "platform_partitions_match": True,
            "sentiment": combined.sentiment.value_counts().to_dict()}


def source_ids():
    result = {}
    for name in FILES:
        ids = pd.read_csv(get_etl_path(name + "_source"), usecols=["review_id"],
                          dtype="string", keep_default_na=False).review_id
        if not ids.is_unique or ids.str.strip().eq("").any():
            raise ValidationError("Invalid source IDs.")
        result[name] = set(ids)
    return result


def verify_quarantine(pipeline):
    for key, filename in [("rejected_data", "rejected_reviews.csv"),
                          ("original_rejected_data", "rejected_reviews_original.csv")]:
        expected = pipeline[key].to_csv(index=False, lineterminator="\r\n").encode("utf-8-sig")
        if (get_etl_path("rejected_records") / filename).read_bytes() != expected:
            raise ValidationError("Stored quarantine differs from the pipeline.")


def publish(frames, protected, pipeline, output):
    config = load_etl_config()
    datasets = {}
    pending = {}
    try:
        for name, filename in FILES.items():
            path = get_etl_path("processed_" + name) / filename
            path.parent.mkdir(parents=True, exist_ok=True)
            temp = path.with_name(f"{uuid4().hex}.tmp")
            pending[path] = temp
            datasets[name] = stage_csv(frames[name], path, temp)
            datasets[name]["source"] = config["paths"][name + "_source"]
        report = reconcile(frames, pipeline["rejected_data"], source_ids())
        verify_quarantine(pipeline)
        if protected_files() != protected:
            raise ValidationError("A source or quarantine file changed.")
        for path, temp in pending.items():
            temp.replace(path)
        for item in datasets.values():
            verify_hash(PROJECT_ROOT / item["path"], item["sha256"])
        report.update(protected_sha256=protected, quarantine_exact=True,
                      csv_round_trip=True, permanently_deleted=0)
        manifest = {"generated_utc": datetime.now(timezone.utc).isoformat(),
                    "encoding": "utf-8-sig", "null_token": NULL, "datasets": datasets,
                    "protected_sha256": protected, "restrictions": config["data_governance"],
                    "usage": "Local academic analysis only. No redistribution or commercial approval."}
        write_json(output / "dataset_manifest.json", manifest)
        write_json(output / "reconciliation.json", report)
        return manifest
    finally:
        for temp in pending.values():
            temp.unlink(missing_ok=True)


def finalize(pipeline, protected):
    data = label_sentiment(pipeline["accepted_data"])
    compatibility, conflicts = validate_staging(data)
    output = get_etl_path("reports") / "final"
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "staging_schema.json", staging_schema())
    write_json(output / "postgres_compatibility.json", compatibility)
    conflicts.to_csv(output / "product_conflicts.csv", index=False, encoding="utf-8-sig")
    frames = {name: data.loc[data.platform.eq(name.title())] for name in ("amazon", "flipkart")}
    frames["combined"] = data
    combined, tables = sentiment_reports(data)
    manifest = publish(frames, protected, pipeline, output)
    summary = {
        "pipeline": pipeline["summary"], "combined": combined,
        "platforms": tables["platform_sentiment_summary"].to_dict("records"),
        "duplicates": pipeline["audits"]["duplicates"]["summary"],
        "compatibility": compatibility, "datasets": manifest["datasets"],
        "missing_brand": int(data.brand.isna().sum()),
        "unclassified": int(data.category.eq("Unclassified").sum()),
        "invalid_fields": len(pipeline["audits"]["type_validation"]["issues"]),
        "completeness_pct": round(float(data.notna().to_numpy().mean() * 100), 4),
        "limitations": ["Rating proxies only", "Currency unverified", "Structural nulls retained",
                        "Product conflicts require review", "Licensing incomplete", "Offline checks only"],
    }
    write_json(output / "etl_metrics.json", summary)
    return summary
