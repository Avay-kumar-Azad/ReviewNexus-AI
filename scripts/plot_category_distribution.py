
"""
ReviewNexus AI
Category Distribution Visualization
"""

from pathlib import Path

import pandas as pd

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]

REPORT_DIRECTORY = (
    ROOT / "reports" / "etl" / "categories"
)

INPUT_FILE = (
    REPORT_DIRECTORY
    / "platform_category_distribution.csv"
)

def main():

    data = pd.read_csv(INPUT_FILE)

    pivot = data.pivot(
        index="category",
        columns="platform",
        values="total_reviews"
    ).fillna(0)

    pivot = pivot.reindex(
        columns=["Amazon", "Flipkart"],
        fill_value=0
    )

    pivot["Total"] = pivot.sum(axis=1)

    pivot = pivot.sort_values(
        "Total",
        ascending=True
    ).drop(columns="Total")

    fig, ax = plt.subplots(
        figsize=(12.8, 7.2)
    )

    fig.patch.set_facecolor("#F1F5F9")
    ax.set_facecolor("#FFFFFF")

    pivot.plot(
        kind="barh",
        ax=ax,
        color=["#FF9900", "#2874F0"],
        width=0.75
    )

    ax.set_title(
        "ReviewNexus AI | Category Distribution",
        fontsize=19,
        fontweight="bold",
        color="#0F172A",
        pad=20
    )

    ax.set_xlabel(
        "Number of Reviews",
        fontsize=12
    )

    ax.set_ylabel("")

    ax.grid(
        axis="x",
        alpha=0.2
    )

    ax.set_axisbelow(True)

    for spine in ax.spines.values():
        spine.set_visible(False)

    ax.legend(
        title="Platform",
        frameon=False
    )

    fig.text(
        0.5,
        0.02,
        "Collected review sample | Rule-based categories",
        ha="center",
        fontsize=10,
        color="#64748B"
    )

    plt.tight_layout(
        rect=[0, 0.05, 1, 1]
    )

    output = (
        REPORT_DIRECTORY
        / "category_distribution.png"
    )

    plt.savefig(
        output,
        dpi=100,
        facecolor=fig.get_facecolor()
    )

    plt.close(fig)

    print("Chart generated successfully.")
    print("Output:", output)

if __name__ == "__main__":
    main()