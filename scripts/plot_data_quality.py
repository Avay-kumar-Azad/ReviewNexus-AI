
"""
ReviewNexus AI
Data Quality Control Visualization
"""

import json

from pathlib import Path

import pandas as pd

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]

REPORT_DIRECTORY = (
    ROOT / "reports" / "etl" / "quality_control"
)


def main():

    with (
        REPORT_DIRECTORY
        / "quality_control_summary.json"
    ).open("r", encoding="utf-8") as file:

        summary = json.load(file)

    metrics = pd.read_csv(
        REPORT_DIRECTORY
        / "data_quality_metrics.csv"
    )

    fig, axes = plt.subplots(
        1, 2,
        figsize=(12.8, 7.2),
        gridspec_kw={"width_ratios": [1, 1.5]}
    )

    fig.patch.set_facecolor("#F1F5F9")

    # Accepted vs rejected records.

    ax = axes[0]

    values = [
        summary["accepted_records"],
        summary["rejected_records"]
    ]

    ax.pie(
        values,
        colors=["#22C55E", "#EF4444"],
        startangle=90,
        wedgeprops={
            "width": 0.28,
            "edgecolor": "white"
        }
    )

    ax.text(
        0, 0.10,
        f'{summary["acceptance_percentage"]:.2f}%',
        ha="center",
        va="center",
        fontsize=25,
        fontweight="bold",
        color="#0F172A"
    )

    ax.text(
        0, -0.12,
        "Acceptance Rate",
        ha="center",
        fontsize=11,
        color="#64748B"
    )

    ax.set_title(
        "Record Acceptance",
        fontsize=15,
        fontweight="bold"
    )

    ax.legend(
        [
            f"Accepted: {values[0]:,}",
            f"Rejected: {values[1]:,}"
        ],
        loc="lower center",
        bbox_to_anchor=(0.5, -0.15),
        frameon=False
    )

    # Quality metrics.

    ax = axes[1]

    ax.set_facecolor("#FFFFFF")

    metrics = metrics.sort_values(
        "percentage"
    )

    bars = ax.barh(
        metrics["metric"],
        metrics["percentage"],
        color="#7C3AED",
        height=0.55
    )

    ax.bar_label(
        bars,
        labels=[
            f"{value:.2f}%"
            for value in metrics["percentage"]
        ],
        padding=4,
        fontsize=10
    )

    ax.set_xlim(0, 115)

    ax.set_title(
        "Data Quality Metrics",
        fontsize=15,
        fontweight="bold"
    )

    ax.grid(
        axis="x",
        alpha=0.2
    )

    ax.set_axisbelow(True)

    for spine in ax.spines.values():
        spine.set_visible(False)

    fig.suptitle(
        "ReviewNexus AI | Data Quality Control",
        fontsize=21,
        fontweight="bold",
        color="#0F172A",
        y=0.96
    )

    fig.text(
        0.5,
        0.88,
        (
            f'Quality Score: '
            f'{summary["data_quality_score"]:.2f}/100'
            f'  |  {summary["data_quality_status"]}'
        ),
        ha="center",
        fontsize=13,
        color="#64748B"
    )

    fig.text(
        0.5,
        0.03,
        "Source records reconciled | Structural quality metrics",
        ha="center",
        fontsize=10,
        color="#64748B"
    )

    plt.tight_layout(
        rect=[0.02, 0.08, 0.98, 0.84]
    )

    output = (
        REPORT_DIRECTORY
        / "data_quality_dashboard.png"
    )

    plt.savefig(
        output,
        dpi=100,
        facecolor=fig.get_facecolor()
    )

    plt.close(fig)

    print("Data quality chart generated.")
    print("Output:", output)


if __name__ == "__main__":
    main()
