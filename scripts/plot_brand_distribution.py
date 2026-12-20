
"""
ReviewNexus AI
Top 15 Brand Distribution Visualization
"""

from pathlib import Path

import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]

REPORT_DIRECTORY = (
    ROOT / "reports" / "etl" / "brands"
)


def main():

    data = pd.read_csv(
        REPORT_DIRECTORY
        / "platform_brand_distribution.csv",
        keep_default_na=False
    )

    data = data.loc[
        data["brand"].str.strip().ne("")
    ]

    pivot = data.pivot(
        index="brand",
        columns="platform",
        values="total_reviews"
    ).fillna(0)

    pivot = pivot.reindex(
        columns=["Amazon", "Flipkart"],
        fill_value=0
    )

    pivot["Total"] = pivot.sum(axis=1)

    pivot = (
        pivot.nlargest(15, "Total")
        .sort_values("Total")
        .drop(columns="Total")
    )

    fig, ax = plt.subplots(
        figsize=(12.8, 7.2)
    )

    fig.patch.set_facecolor("#F1F5F9")
    ax.set_facecolor("#FFFFFF")

    if pivot.empty:

        ax.text(
            0.5, 0.5,
            "No available brand data",
            ha="center",
            va="center",
            transform=ax.transAxes
        )

    else:

        pivot.plot(
            kind="barh",
            ax=ax,
            color=["#FF9900", "#2874F0"],
            width=0.75
        )

        ax.legend(
            title="Platform",
            frameon=False
        )

    ax.set_title(
        "ReviewNexus AI | Top 15 Brands",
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

    ax.grid(axis="x", alpha=0.2)
    ax.set_axisbelow(True)

    for spine in ax.spines.values():
        spine.set_visible(False)

    fig.text(
        0.5,
        0.02,
        "Collected review sample | Missing brands excluded",
        ha="center",
        fontsize=10,
        color="#64748B"
    )

    plt.tight_layout(
        rect=[0, 0.05, 1, 1]
    )

    output = (
        REPORT_DIRECTORY
        / "brand_distribution.png"
    )

    plt.savefig(
        output,
        dpi=100,
        facecolor=fig.get_facecolor()
    )

    plt.close(fig)

    print("Brand chart generated successfully.")
    print("Output:", output)


if __name__ == "__main__":
    main()
