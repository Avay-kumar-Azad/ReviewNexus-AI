"""Recheck published artifacts and build the final report from metrics and pytest XML."""

import json
from pathlib import Path
import sys
from xml.etree import ElementTree

from matplotlib.figure import Figure
from matplotlib.image import imread
from matplotlib.patches import Rectangle
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.etl.etl_config import PROJECT_ROOT, get_etl_path
from services.etl.final_datasets import (
    load_export, protected_files, reconcile, source_ids, verify_hash, write_json,
)
from services.etl.postgres_validation import validate_staging
from services.exceptions import ValidationError


def plot(metrics, path):
    fig = Figure(figsize=(12.8, 7.2), dpi=100, facecolor="#F1F5F9")
    ink, gray, violet = "#0F172A", "#475569", "#6D28D9"

    def text(x, y, label, size=13, color=ink, bold=False, align="left"):
        fig.text(x, y, label, fontsize=size, color=color, va="center", ha=align,
                 weight="bold" if bold else "normal")

    def block(x, y, w, h, color="white"):
        fig.add_artist(Rectangle((x, y), w, h, facecolor=color, linewidth=0))

    logo = fig.add_axes([.035, .855, .06, .105])
    logo.imshow(imread(PROJECT_ROOT / "assets/branding/logo_icon.png"))
    logo.set_axis_off()
    text(.103, .908, "ReviewNexus AI", 18, ink, True)
    text(.956, .908, "DAY 05    /    ETL VERIFICATION", 12, violet, True, "right")
    text(.042, .775, "From source reviews to accepted records", 26, ink, True)
    qc, stats = metrics["pipeline"], metrics["combined"]
    for i, (label, value) in enumerate([
        ("Source reviews", f"{qc['input_records']:,}"),
        ("Accepted", f"{qc['accepted_records']:,}"),
        ("Quarantined", f"{qc['rejected_records']:,}"),
        ("Unexplained loss", f"{qc['unexplained_record_loss']:,}"),
    ]):
        x = .042 + i * .232
        block(x, .535, .217, .16)
        text(x + .017, .648, label, 13, gray)
        text(x + .017, .578, value, 22, violet if i == 1 else ink, True)
    block(.042, .13, .542, .365)
    text(.06, .443, "Sentiment from ratings", 16, ink, True)
    for i, (name, color) in enumerate([("positive", "#00866B"), ("neutral", violet),
                                        ("negative", "#CF4052")]):
        y = .355 - .085 * i
        pct = stats[name + "_pct"]
        text(.06, y, name.title())
        block(.159, y - .014, .227, .028, "#E9EDF5")
        block(.159, y - .014, .227 * pct / 100, .028, color)
        text(.466, y, f"{stats[name + '_count']:,}", 12, gray, False, "right")
        text(.565, y, f"{pct:.2f}%", 13, ink, True, "right")
    block(.598, .13, .357, .365)
    text(.62, .443, "Accepted by platform", 16, ink, True)
    for i, row in enumerate(metrics["platforms"]):
        y = .355 - .085 * i
        text(.62, y, row["platform"])
        text(.93, y, f"{row['reviews']:,}", 15, ink, True, "right")
    text(.62, .185, "Average rating", 13, gray)
    text(.93, .185, f"{stats['average_rating']:.2f} / 5", 15, violet, True, "right")
    text(.042, .066, f"{qc['accepted_records_with_warnings']:,} accepted with warnings    /    "
         f"{qc['duplicate_candidates']:,} potential duplicates retained", 12, gray)
    text(.955, .066, "Offline staging checks passed", 12, "#00735D", True, "right")
    fig.savefig(path, dpi=100)


def main():
    directory = get_etl_path("reports") / "final"

    def read(name):
        return json.loads((directory / name).read_text(encoding="utf-8"))

    metrics = read("etl_metrics.json")
    manifest = read("dataset_manifest.json")
    if protected_files() != manifest["protected_sha256"] or metrics["datasets"] != manifest["datasets"]:
        raise ValidationError("Manifest or protected file mismatch.")
    frames = {}
    for name, entry in manifest["datasets"].items():
        path = PROJECT_ROOT / entry["path"]
        verify_hash(path, entry["sha256"])
        frame = load_export(path, entry["types"])
        if (frame.shape != (entry["records"], entry["columns"]) or
                frame.isna().sum().to_dict() != entry["missing"] or
                frame.sentiment.value_counts().to_dict() != entry["sentiment"]):
            raise ValidationError("Published dataset statistics mismatch.")
        frames[name] = frame
    compatibility, _ = validate_staging(frames["combined"])
    if compatibility != metrics["compatibility"]:
        raise ValidationError("Published staging checks changed.")
    rejected = pd.read_csv(get_etl_path("rejected_records") / "rejected_reviews.csv",
                           dtype="string", keep_default_na=False)
    check = reconcile(frames, rejected, source_ids())
    saved = read("reconciliation.json")
    if any(saved[key] != value for key, value in check.items()):
        raise ValidationError("Published reconciliation mismatch.")
    tests = directory / "tests.xml"
    suite = ElementTree.parse(tests).find(".//testsuite")
    results = {key: int(suite.attrib[key]) for key in ("tests", "errors", "failures", "skipped")}
    if not results["tests"] or any(results[k] for k in ("errors", "failures", "skipped")):
        raise ValidationError("Regression gate failed.")
    metrics.update(tests=results, test_seconds=float(suite.attrib["time"]),
                   reconciliation=saved, generated_utc=manifest["generated_utc"])
    plot(metrics, directory / "final_etl_summary.png")
    write_json(directory / "final_etl_summary.json", metrics)
    print(check, results)


if __name__ == "__main__":
    main()
