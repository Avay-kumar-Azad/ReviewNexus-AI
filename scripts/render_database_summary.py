"""Render the local Day 6 verification summary from measured results."""

import json
from pathlib import Path
from xml.etree import ElementTree

from matplotlib.figure import Figure
from matplotlib.image import imread
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports/database"


def main():
    report = json.loads((REPORTS / "schema_verification.json").read_text())
    suite = ElementTree.parse(REPORTS / "tests.xml").find("testsuite")
    if not report["passed"] or any(int(suite.get(k)) for k in ("failures", "errors", "skipped")):
        raise ValueError("Complete verification before rendering.")
    fig = Figure(figsize=(12.8, 7.2), dpi=100, facecolor="#F1F5F9")
    navy, purple, gray = "#0F172A", "#7C3AED", "#475569"

    def label(x, y, value, size=14, color=navy, bold=False, align="left"):
        fig.text(x, y, str(value), fontsize=size, color=color, weight="bold" if bold else "normal",
                 ha=align, va="center")

    def block(x, y, w, h, fill="white"):
        fig.add_artist(Rectangle((x, y), w, h, facecolor=fill, linewidth=0))

    icon = fig.add_axes([.035, .84, .066, .12])
    icon.imshow(imread(ROOT / "assets/branding/logo_icon.png"))
    icon.set_axis_off()
    label(.11, .9, "ReviewNexus AI", 18, navy, True)
    label(.95, .9, "DAY 06    /    POSTGRESQL " + report["version"], 13, purple, True, "right")
    label(.046, .775, "Database structure verified", 28, navy, True)
    label(.95, .77, report["database"] + "    /    " + report["encoding"], 14, gray, False, "right")
    for i, (caption, key) in enumerate([("Tables", "tables"), ("Columns", "columns"),
                                       ("Constraints", "total_constraints"), ("Indexes", "indexes")]):
        x = .046 + i * .23
        block(x, .505, .212, .18)
        block(x, .505, .005, .18, purple)
        label(x+.023, .635, caption, 13, gray)
        label(x+.023, .557, report[key], 24, navy, True)
    for x, title, pairs in [
        (.046, "Reference records", [("Platforms", "platforms"), ("Product categories", "categories"),
                                     ("Complaint categories", "complaint_categories")]),
        (.51, "Key constraints", [("Primary keys", "p"), ("Foreign keys", "f"), ("Unique constraints", "u")])
    ]:
        block(x, .142, .438, .32)
        label(x+.022, .406, title, 16, navy, True)
        for i, (name, key) in enumerate(pairs):
            y = .333 - i*.068
            label(x+.022, y, name, 13, gray)
            label(x+.407, y, {**report["row_counts"], **report["constraint_counts"]}[key],
                  15, purple, True, "right")
    label(.046, .073, f"{suite.get('tests')} tests passed    /    {report['row_counts']['reviews']} reviews loaded", 13, navy, True)
    label(.95, .073, "Read-only verification    /    " + report["checked_utc"][:10], 12, gray, False, "right")
    fig.savefig(REPORTS / "day6_summary.png", dpi=100)


if __name__ == "__main__":
    main()
