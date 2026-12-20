"""Derive the editable ERD, print diagram and overview from Day 6 SQL."""

from pathlib import Path
import re

from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "documentation/database"
NAVY, PURPLE, SKY, BG = "#0F172A", "#7C3AED", "#38BDF8", "#F1F5F9"
GRID = [
    ["categories", "products", "reviews", "sentiment_results"],
    ["brands", "platforms", "customers", "review_complaints"],
    ["ai_insights", "users", "analysis_history", "complaint_categories"],
]


def schema():
    sql = (ROOT / "sql/02_create_tables.sql").read_text(encoding="ascii")
    tables, links = {}, {}
    for name, block in re.findall(r"CREATE TABLE public\.(\w+) \(\n(.*?)\n\);", sql, re.S):
        fields = {}
        for line in block.splitlines():
            match = re.match(r"    ([a-z_]+) (\w+)", line)
            if match:
                field, dtype = match.groups()
                fields[field] = [dtype, "PRIMARY KEY" in line, "REFERENCES" in line,
                                 "NOT NULL" not in line and "PRIMARY KEY" not in line]
            if line.strip().startswith("PRIMARY KEY"):
                for key in line.split("(")[1].split(")")[0].split(", "):
                    fields[key][1] = True
            ref = re.search(r"REFERENCES public\.(\w+)", line)
            if ref:
                keys = [field] if match else line.split("(")[1].split(")")[0].split(", ")
                for key in keys:
                    fields[key][2] = True
                links[name, ref[1]] = any(fields[k][3] for k in keys)
        tables[name] = fields
    if set(tables) != {t for row in GRID for t in row} or len(links) != sql.count("REFERENCES"):
        raise ValueError("Update the diagram layout to match the schema.")
    return tables, links


def mermaid(tables, links):
    lines = ["erDiagram"]
    for table, fields in tables.items():
        lines.append(f"    {table} {{")
        for field, (dtype, pk, fk, nullable) in fields.items():
            flags = ", ".join(x for x, enabled in [("PK", pk), ("FK", fk)] if enabled)
            lines.append(f"        {dtype} {field} {flags}".rstrip())
        lines.append("    }")
    for (child, parent), optional in links.items():
        lines.append(f"    {parent} {'|o' if optional else '||'}--o{{ {child} : relates")
    (DOCS / "reviewnexus.mmd").write_text("\n".join(lines) + "\n", encoding="utf-8")


def draw(tables, links, detailed):
    fig = Figure(figsize=(32, 23) if detailed else (12.8, 7.2), dpi=100, facecolor=BG)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 4), ylim=(3.55, -.40))
    ax.axis("off")
    positions = {table: (col + .5, row + .57) for row, names in enumerate(GRID)
                 for col, table in enumerate(names)}
    h = .417 if detailed else .315
    w = .397

    def text(x, y, label, size, color=NAVY, bold=False, ha="left", **kwargs):
        ax.text(x, y, label, fontsize=size * (1.95 if detailed else 1), color=color,
                weight="bold" if bold else "normal", ha=ha, va="center", **kwargs)

    text(.105, -.22, "ReviewNexus AI", 16, PURPLE, True)
    text(.84, -.22, "Relational design" if detailed else "Database architecture", 16, NAVY, True)
    text(3.89, -.22, f"POSTGRESQL    /    {len(tables)} TABLES", 10, NAVY, True, "right")
    for (child, parent), optional in links.items():
        x, y = positions[parent]
        u, v = positions[child]
        if x == u:
            sign = 1 if v > y else -1
            points = [(x, y + h*sign), (u, v - h*sign)]
        elif y == v:
            sign = 1 if u > x else -1
            points = [(x + w*sign, y), (u - w*sign, v)]
        elif parent == "brands":
            points = [(x, y-h), (x, y-.5), (u-.23, y-.5), (u-.23, v+h)]
        elif child == "review_complaints":
            points = [(x+.23, y+h), (x+.23, y+.5), (u, y+.5), (u, v-h)]
        else:
            raise ValueError("Unrouted relationship")
        ax.plot(*zip(*points), color=PURPLE, linewidth=2 if detailed else 1.5)
        for index, label in [(0, "0..1" if optional else "1"), (-1, "*")]:
            a, b = points[index]
            c, d = points[1 if index == 0 else -2]
            offset = .032
            text(a + (offset if c>a else -offset if c<a else .039),
                 b + (offset if d>b else -offset if d<b else -.055),
                 label, 7.5, PURPLE, True, "center")

    for table, (x, y) in positions.items():
        feature = table in ("sentiment_results", "review_complaints", "users",
                            "analysis_history", "ai_insights")
        fill = PURPLE if feature else NAVY
        for height, color in [(h*2, "white"), (.112 if detailed else .255, fill)]:
            ax.add_patch(FancyBboxPatch((x-w, y-h), w*2, height,
                         boxstyle="round,pad=0,rounding_size=0.019", fc=color, ec="none"))
        text(x, y-h+(.056 if detailed else .127), table, 11, "white", True, "center")
        if detailed:
            for i, (field, (dtype, pk, fk, nullable)) in enumerate(tables[table].items()):
                yy = y-h+.15+i*.044
                flags = "P/F" if pk and fk else "PK" if pk else "FK" if fk else ""
                text(x-w+.02, yy, flags, 6.8, PURPLE, True)
                text(x-w+.112, yy, field + (" ?" if nullable else ""), 7.6)
                text(x+w-.018, yy, dtype, 6.7, "#475569", False, "right")
        else:
            text(x, y+.083, f"{len(tables[table])} columns", 11, NAVY, True, "center")
            text(x, y+.214, "Future feature" if feature else "Reference data" if table in
                 ("platforms", "categories", "complaint_categories") else "Review data",
                 9.5, "#475569", False, "center")
        ax.plot([x-w+.035, x-w+.035], [y-h+.032, y-h+(.08 if detailed else .22)],
                color=SKY, linewidth=3)
    text(.105, 3.33, "1   required     0..1   optional     *   zero or more", 9, NAVY, True)
    text(3.89, 3.33, "P/F   primary + foreign key      ?   nullable" if detailed else
         "Reviews and complaints link many-to-many", 9, NAVY, False, "right")
    path = DOCS / ("reviewnexus_erd.svg" if detailed else "architecture.png")
    fig.savefig(path)
    if detailed:
        # Matplotlib leaves spaces at the ends of SVG path lines.
        lines = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    design = schema()
    mermaid(*design)
    draw(*design, True)
    draw(*design, False)
