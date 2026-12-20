from powerbi.build import (
    BASE,
    PROJECT,
    NAME,
    MODEL,
    REPORT,
    DAX,
    build_model,
    tag,
    write,
)
import json

THEME = dict(
    name="ReviewNexus AI",
    dataColors=[
        "#7C3AED",
        "#38BDF8",
        "#22C55E",
        "#EAB308",
        "#EF4444",
        "#FF9900",
        "#2874F0",
        "#64748B",
        "#EDE9FE",
    ],
    background="#FFFFFF",
    foreground="#0F172A",
    tableAccent="#7C3AED",
    good="#22C55E",
    bad="#EF4444",
    neutral="#EAB308",
    textClasses={
        k: dict(fontFace="Segoe UI", fontSize=n, color="#0F172A")
        for k, n in [("title", 14), ("callout", 29), ("label", 11), ("header", 12)]
    },
)
ROOT = "https://developer.microsoft.com/json-schemas/fabric/"


def schema(name, version):
    return {
        "$schema": ROOT
        + "item/report/definition/"
        + name
        + "/"
        + version
        + "/schema.json"
    }


def literal(s):
    v = ("'" + s.replace("'", "''") + "'") if isinstance(s, str) else str(s).lower()
    return dict(expr=dict(Literal=dict(Value=v)))


def ref(k):
    measure = k in DAX
    t, col = ("Reviews", k) if measure else k.split(".")
    field = {
        ("Measure" if measure else "Column"): dict(
            Expression=dict(SourceRef=dict(Entity=t)), Property=col
        )
    }
    return dict(field=field, queryRef=t + "." + col, nativeQueryRef=col)


def prop(**props):
    return [dict(properties=props)]


def visual(typ, title, roles, sort=None):
    v = dict(
        visualType=typ,
        visualContainerObjects=dict(
            title=prop(show=literal(True), text=literal(title))
        ),
    )
    if roles:
        q = dict(
            queryState={
                role: dict(projections=[ref(k) for k in keys])
                for role, keys in roles.items()
            }
        )
        if sort:
            q["sortDefinition"] = dict(
                sort=[dict(field=ref(sort[0])["field"], direction=sort[1])]
            )
        v["query"] = q
    if typ == "slicer":
        v["objects"] = dict(data=prop(mode=literal("Dropdown")))
    if typ == "pageNavigator":
        v.pop("visualContainerObjects")
    return v


A = "Total Reviews"
B = "Customer Satisfaction Percentage"
C = "Detected Complaint Rate"
D = "Complaint Associations"
F = "Average Rating"
G = "Complaint-Flagged Reviews"
plat = "Platforms.platform"
cat = "Categories.category"
rating = "Reviews.rating"
proxy = "Reviews.proxy"
pred = "Reviews.prediction"
period = "Calendar.period"
prod = "Products.product_label"
brand = "Brands.brand_label"
issue = "Issues.issue"
date = "Calendar.yr"


def chart(title, dim, value=A, kind="clusteredBarChart", series=None, asc=False):
    roles = {"Category": [dim], "Y": [value]}
    if series:
        roles["Series"] = [series]
    sort = (
        (dim, "Ascending")
        if dim in (period, rating)
        else (value, "Ascending" if asc else "Descending")
    )
    return kind, title, roles, sort


def grid(title, *keys):
    return "tableEx", title, {"Values": keys}, None


def matrix(title, rows, cols, *values):
    return "pivotTable", title, dict(Rows=[rows], Columns=[cols], Values=values), None


def curve(title, value, series=None):
    return chart(title, period, value, "lineChart", series)


PAGES = [
    (
        "Executive Overview",
        [plat, cat, date],
        [A, "Total Products", "Known Brands", F, B, C],
        [
            chart("Collected sample", plat, A, "donutChart"),
            chart("Star ratings", rating, A, "clusteredColumnChart"),
            chart("Rating proxies", proxy),
            chart("Category satisfaction", cat, B),
            chart("Marketplace satisfaction", plat, B),
            curve("Dated reviews only", "Monthly Review Count"),
        ],
    ),
    (
        "Amazon vs Flipkart",
        [cat, rating, proxy],
        [
            "Amazon Reviews",
            "Flipkart Reviews",
            "Amazon Average Rating",
            "Flipkart Average Rating",
            "Amazon Satisfaction Percentage",
            "Flipkart Satisfaction Percentage",
        ],
        [
            chart("Sample volume", plat),
            chart("Unequal product coverage", plat, "Total Products"),
            chart("Rating mix", rating, A, "clusteredColumnChart", plat),
            chart("Proxy mix", proxy, A, "clusteredBarChart", plat),
            chart("Heuristic issue rate", plat, C),
            matrix("Category satisfaction", cat, plat, B),
        ],
    ),
    (
        "Sentiment Analytics",
        [plat, cat, date],
        [
            "Positive Rating Proxy Reviews",
            "Neutral Rating Proxy Reviews",
            "Negative Rating Proxy Reviews",
            "Held-Out Accuracy",
            "Held-Out Macro F1",
            "Neutral-Class F1",
        ],
        [
            chart("Rating proxy", proxy),
            chart("ML predictions", pred),
            matrix("Proxy × prediction", proxy, pred, A),
            chart("Proxies by market", plat, A, "clusteredBarChart", proxy),
            chart("Proxies by category", cat, A, "clusteredBarChart", proxy),
            curve("Dated sentiment", "Monthly Review Count", proxy),
        ],
    ),
    (
        "Product Performance",
        [plat, prod, "Threshold.minimum"],
        ["Total Products", "Known Brands", "Total Categories", "Minimum Reviews"],
        [
            chart("Highest rated", prod, "Eligible Rating"),
            chart("Lowest rated", prod, "Eligible Rating", asc=True),
            grid(
                "Satisfaction rank",
                prod,
                "Product Satisfaction Rank",
                "Eligible Satisfaction",
            ),
            matrix("Categories and brands", cat, brand, "Eligible Satisfaction"),
            (
                "scatterChart",
                "Volume vs satisfaction",
                {
                    "Category": [prod],
                    "X": ["Product Review Count"],
                    "Y": ["Eligible Satisfaction"],
                },
                None,
            ),
            grid(
                "Product performance",
                prod,
                "Product Review Count",
                "Eligible Rating",
                "Eligible Satisfaction",
                "Eligible Complaint Rate",
            ),
        ],
    ),
    (
        "Complaint Analytics",
        [plat, issue, date],
        [G, D, C, "Reviews With Multiple Complaints"],
        [
            chart("Heuristic associations", issue, D),
            (
                "lineClusteredColumnComboChart",
                "Pareto · cumulative share",
                {
                    "Category": [issue],
                    "Y": [D],
                    "Y2": ["Cumulative Complaint Percentage"],
                },
                (D, "Descending"),
            ),
            chart("Market detection rate", plat, C),
            matrix("Issue concentration", cat, issue, D),
            chart("Product opportunities · ≥10", prod, "Eligible Complaint Rate"),
            curve("Dated detection rate", "Dated Complaint Rate"),
        ],
    ),
    (
        "AI Business Insights",
        ["Briefs.topic", "Briefs.scope", "Briefs.generator"],
        [
            "Latest Approved AI Insight Date",
            "Held-Out Macro F1",
            "Rating Proxy and Prediction Agreement",
        ],
        [
            grid("Executive summary", "Briefs.summary"),
            grid("Findings and platform comparison", "Briefs.findings"),
            grid("Risks and opportunities", "Briefs.risks", "Briefs.opportunities"),
            grid("Product and complaint actions", "Briefs.recommendations"),
            grid("Sentiment and model context", "Briefs.topic", "Briefs.scope"),
            grid("Source and evidence", "Briefs.generator", "Briefs.evidence"),
        ],
    ),
]


def build():
    build_model()
    write(
        PROJECT / (NAME + ".pbip"),
        {
            "$schema": ROOT + "pbip/pbipProperties/1.0.0/schema.json",
            "version": "1.0",
            "artifacts": [dict(report=dict(path=REPORT.name))],
            "settings": dict(enableAutoRecovery=True),
        },
    )
    write(
        MODEL / "definition.pbism",
        {
            "$schema": ROOT
            + "item/semanticModel/definitionProperties/1.0.0/schema.json",
            "version": "1.0",
            "settings": {},
        },
    )
    write(
        REPORT / "definition.pbir",
        {
            "$schema": ROOT + "item/report/definitionProperties/2.0.0/schema.json",
            "version": "4.0",
            "datasetReference": {"byPath": {"path": "../" + MODEL.name}},
        },
    )
    dest = REPORT / "definition"
    write(
        dest / "version.json",
        dict(**schema("versionMetadata", "1.0.0"), version="2.0.0"),
    )
    write(BASE / "themes/ReviewNexus.json", THEME)
    write(REPORT / "StaticResources/RegisteredResources/ReviewNexus.json", THEME)
    write(
        dest / "report.json",
        dict(
            **schema("report", "2.1.0"),
            themeCollection=dict(
                customTheme=dict(
                    name="ReviewNexus.json",
                    reportVersionAtImport="5.59",
                    type="RegisteredResources",
                )
            ),
            resourcePackages=[
                dict(
                    name="RegisteredResources",
                    type="RegisteredResources",
                    items=[
                        dict(
                            name="ReviewNexus.json",
                            path="ReviewNexus.json",
                            type="CustomTheme",
                        )
                    ],
                )
            ],
        ),
    )
    order = [tag(p[0]) for p in PAGES]
    write(
        dest / "pages/pages.json",
        dict(
            **schema("pagesMetadata", "1.0.0"), pageOrder=order, activePageName=order[0]
        ),
    )
    for idx, (title, filters, kpis, charts) in enumerate(PAGES):
        page = dest / "pages" / order[idx]
        bg = {"solid": {"color": literal("#F1F5F9")}}
        write(
            page / "page.json",
            dict(
                **schema("page", "2.0.0"),
                name=order[idx],
                displayName=title,
                displayOption="FitToPage",
                width=1280,
                height=720,
                objects=dict(background=prop(color=bg, transparency=literal("0D"))),
            ),
        )
        layout = []

        def place(x, y, w, h, kind, label, roles, sort=None):
            z = len(layout)
            ident = tag(title + str(z))
            pos = dict(x=x, y=y, width=w, height=h, z=z, tabOrder=z)
            body = visual(kind, label, roles, sort)
            write(
                page / "visuals" / ident / "visual.json",
                dict(
                    **schema("visualContainer", "2.1.0"),
                    name=ident,
                    position=pos,
                    visual=body,
                ),
            )
            layout.append(
                dict(
                    position=pos,
                    title=label,
                    type=kind,
                    bindings=roles,
                    sorting=sort,
                    filters=filters,
                    interaction="page navigation"
                    if not roles
                    else "native filter context unless disconnected",
                    theme=THEME["name"],
                )
            )

        place(16, 12, 1248, 44, "pageNavigator", "Pages", {})
        for j, k in enumerate(filters):
            place(
                16 + j * 420,
                66,
                408,
                64,
                "slicer",
                k.split(".")[1].replace("_", " ").title(),
                {"Values": [k]},
            )
        w = 1260 // len(kpis)
        for j, k in enumerate(kpis):
            place(16 + j * w, 140, w - 12, 92, "card", k, {"Values": [k]})
        for j, s in enumerate(charts):
            place(16 + j % 3 * 420, 242 + j // 3 * 196, 408, 184, *s)
        place(
            16,
            634,
            1248,
            72,
            "card",
            "ReviewNexus AI  /  "
            + title
            + "  ·  Sample  /  stored AI only, independent of slicers",
            {"Values": ["Insight Status"]},
        )
        write(
            BASE / "layouts" / f"{idx + 1:02}.json",
            dict(page=title, width=1280, height=720, visuals=layout),
        )


    # Native SQL templates remain offline references for the reconciliation tests.
    # Desktop consumes only the production navigation partitions.
    from powerbi.repair import repair

    repair()


if __name__ == "__main__":
    build()
