"""Build sentiment reports locally without saving the enriched reviews."""

import json
from pathlib import Path
import sys

import pandas as pd
from matplotlib.figure import Figure
from matplotlib.image import imread
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from services.etl.etl_config import get_etl_path
from services.etl.extract_service import calculate_checksum
from services.etl.pipeline_service import run_etl_pipeline
from services.etl.sentiment_labeling_service import (
    compare_flipkart, label_sentiment, sentiment_reports,
)
from services.exceptions import DatasetError, ValidationError


def plot_distribution(table, stats, path):
    fig = Figure(figsize=(12.8, 7.2), dpi=100, facecolor="#F1F5F9")
    ink = "#0F172A"
    faint = "#475569"

    def text(x, y, value, size, color=ink, weight="normal", align="left"):
        fig.text(x, y, value, fontsize=size, color=color, weight=weight,
                 va="center", ha=align)

    icon = fig.add_axes([.05, .855, .06, .105])
    icon.imshow(imread(ROOT / "assets/branding/logo_icon.png"))
    icon.set_axis_off()
    text(.12, .91, "ReviewNexus AI", 19, weight="bold")
    text(.945, .91, "AMAZON   /   FLIPKART", 12, "#7C3AED", "bold", "right")
    text(.055, .77, "Rating-based sentiment", 30, weight="bold")
    text(.055, .696, f"{stats['reviews']:,} accepted reviews   /   "
         f"{stats['average_rating']:.2f} average rating out of 5", 15, faint)
    fig.add_artist(Rectangle((.05, .175), .90, .45, color="white", zorder=-2))
    for row, y, color in zip(table.itertuples(), [.54, .40, .26],
                             ["#00866B", "#7C3AED", "#D64150"]):
        text(.078, y, row.sentiment, 16, weight="bold")
        for width, shade in [(1, "#E9EDF5"), (row.percentage / 100, color)]:
            fig.add_artist(Rectangle((.225, y - .022), width * .46, .044,
                                     color=shade, linewidth=0))
        text(.81, y, f"{row.reviews:,}", 16, faint, align="right")
        text(.925, y, f"{row.percentage:.2f}%", 17, ink, "bold", "right")
    text(.055, .09, "Proxy labels from ratings     •     Positive  4–5     /     Neutral  3     /     Negative  1–2", 13, faint)
    fig.savefig(path, dpi=100)


def main():
    source = get_etl_path("flipkart_source_sentiment")
    digest = calculate_checksum(source)
    pipeline = run_etl_pipeline()
    qc = pipeline["summary"]
    enriched = label_sentiment(pipeline["accepted_data"])
    if (len(enriched) != qc["accepted_records"] or
            enriched.review_id.isin(pipeline["rejected_data"].review_id).any()):
        raise ValidationError("Unexpected accepted review IDs.")
    del pipeline
    combined, reports = sentiment_reports(enriched)
    sidecar = pd.read_csv(source, encoding="utf-8-sig", dtype="string", keep_default_na=False)
    comparison, tables = compare_flipkart(enriched, sidecar)
    if calculate_checksum(source) != digest:
        raise DatasetError("Flipkart sidecar changed during processing.")
    reports.update(tables)
    summary = {
        "combined": combined, "flipkart_comparison": comparison,
        "platforms": reports["platform_sentiment_summary"].to_dict("records"),
        "dimensions": list(enriched.shape), "sentiment_label_source": "rating_based",
        "satisfaction_definition": "Percentage of accepted ratings equal to 4 or 5",
        "input_records": qc["input_records"], "quarantined": qc["rejected_records"],
        "source_sha256": qc["sha256_after"], "sidecar_sha256": digest,
        "reconciled": qc["source_to_output_reconciliation"],
    }
    payload = json.dumps(summary, indent=2, allow_nan=False)
    output = get_etl_path("reports") / "sentiment"
    output.mkdir(parents=True, exist_ok=True)
    for name, frame in reports.items():
        frame.to_csv(output / (name + ".csv"), index=False, encoding="utf-8-sig")
    plot_distribution(reports["sentiment_distribution"], combined,
                      output / "sentiment_distribution.png")
    (output / "sentiment_labeling_summary.json").write_text(payload, encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
