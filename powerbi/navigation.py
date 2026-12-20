"""Desktop partition sources using connector navigation, never raw SQL."""

import json
from powerbi.build import BASE, PRIVATE, fields, quote, tables

DB = "Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false, HierarchicalNavigation=false])"


def select(table, columns):
    return (
        'Table.SelectColumns(Database{[Schema="public", Item="'
        + table
        + '"]}[Data], {'
        + ", ".join(map(quote, columns.split()))
        + "})"
    )


def rename(table, columns):
    return (
        "Table.RenameColumns("
        + table
        + ", {"
        + ", ".join(
            "{" + quote(old) + ", " + quote(new) + "}" for old, new in columns.items()
        )
        + "})"
    )


KEY = 'each [platform] & ":" & Text.Lower(Binary.ToText(Text.ToBinary([product], TextEncoding.Utf8), BinaryEncoding.Hex), "en-US")'
SOURCES = {
    "Platforms": rename(
        select("platforms", "platform_name"), {"platform_name": "platform"}
    ),
    "Categories": rename(
        select("categories", "category_name"), {"category_name": "category"}
    ),
    "Issues": rename(
        select("complaint_categories", "complaint_name"), {"complaint_name": "issue"}
    ),
    "Associations": rename(
        select("rn_complaints", "review_id issue"), {"review_id": "review_key"}
    ),
}


def steps(t):
    if t == "Threshold":
        return ['Rows = #table({"minimum"}, {{10},{20},{30},{50},{100},{200}})']
    if t in SOURCES:
        return [DB, "Rows = " + SOURCES[t]]
    if t == "Brands":
        return [
            DB,
            "Source = " + select("brands", "brand_id brand_name"),
            'Labeled = Table.AddColumn(Source, "brand_label", each [brand_name] & " [" & Number.ToText([brand_id], "0", "en-US") & "]", type text)',
            "Rows = " + rename("Labeled", {"brand_id": "brand_key"}),
        ]
    if t == "Calendar":
        return [
            DB,
            "Dates = List.Buffer(List.RemoveNulls("
            + select("rn_sample", "review_date")
            + "[review_date]))",
            "First = Date.StartOfYear(Date.From(List.Min(Dates)))",
            "Last = Date.EndOfYear(Date.From(List.Max(Dates)))",
            'Days = Table.FromColumns({List.Dates(First,Duration.Days(Last-First)+1,#duration(1,0,0,0))},{"day"})',
            'Months = Table.AddColumn(Days,"period",each Date.ToText([day],"yyyy-MM","en-US"),type text)',
            'Rows = Table.AddColumn(Months,"yr",each Date.Year([day]),Int64.Type)',
        ]
    if t == "Products":
        return [
            DB,
            "Pairs = Table.Distinct(" + select("rn_sample", "platform product") + ")",
            'Keys = Table.AddColumn(Pairs,"product_key",' + KEY + ", type text)",
            'Rows = Table.AddColumn(Keys,"product_label",each [platform] & " / " & [product] & " [" & Text.AfterDelimiter([product_key],":") & "]", type text)',
        ]
    if t != "Reviews":
        raise ValueError(t)
    return [
        DB,
        "Sample = "
        + select(
            "rn_sample",
            "review_id platform product category brand review_date rating sentiment",
        ),
        'Keys = Table.AddColumn(Sample,"product_key",' + KEY + ", type text)",
        "BrandMap = " + select("brands", "brand_name brand_id"),
        'BrandJoin = Table.NestedJoin(Keys,{"brand"},BrandMap,{"brand_name"},"mapped",JoinKind.LeftOuter)',
        'Mapped = Table.ExpandTableColumn(BrandJoin,"mapped",{"brand_id"},{"brand_key"})',
        "Scores = "
        + select(
            "sentiment_results",
            "review_id predicted_sentiment model_version predicted_at result_id",
        ),
        'Current = Table.SelectRows(Scores,each [model_version]="PUBLICATION_MODEL_UNSET")',
        'Sorted = Table.Buffer(Table.Sort(Current,{{"predicted_at",Order.Descending},{"result_id",Order.Descending}}))',
        'Latest = Table.Distinct(Sorted,{"review_id"})',
        'Joined = Table.NestedJoin(Mapped,{"review_id"},Latest,{"review_id"},"scores",JoinKind.LeftOuter)',
        'Expanded = Table.ExpandTableColumn(Joined,"scores",{"predicted_sentiment"},{"prediction"})',
        "Rows = "
        + rename(
            "Expanded",
            {
                "review_id": "review_key",
                "review_date": "observed",
                "sentiment": "proxy",
            },
        ),
    ]


def partition(t, spec):
    cols = fields(spec)
    pairs = ", ".join("{" + quote(k) + ", " + v[1] + "}" for k, v in cols.items())
    steps_m = steps(t) + [
        "Selected = Table.SelectColumns(Rows,{" + ", ".join(map(quote, cols)) + "})",
        "Typed = Table.TransformColumnTypes(Selected,{" + pairs + "})",
    ]
    result = "Typed"
    if t == "Reviews":
        result = 'Table.TransformColumns(Typed, {{"rating", each if List.Contains({1,2,3,4,5}, _) then _ else error "Invalid rating", Int64.Type}})'
    return "let\n    " + ",\n    ".join(steps_m) + "\nin\n    " + result


def briefing(default):
    path = PRIVATE / "final/approved_insights.json"
    if not path.exists():
        return default
    rows = json.loads(path.read_text(encoding="utf8"))
    assert len(rows) == 6 and len({r["topic"] for r in rows}) == 6

    def mtext(x):
        return quote(x.replace("#", "#(#)").replace("\n", " ").replace("\r", " "))

    records = []
    for r in rows:
        values = [
            r[k]
            for k in [
                "topic",
                "summary",
                "findings",
                "risks",
                "opportunities",
                "recommendations",
            ]
        ]
        values.extend(
            [
                json.dumps(r["evidence"]),
                r["scope"] + " " + r["limitations"],
                r["generator"],
            ]
        )
        records.append(
            "{DateTimeZone.RemoveZone(DateTimeZone.SwitchZone(DateTimeZone.FromText("
            + mtext(r["approved"])
            + "),0)), "
            + ", ".join(map(mtext, values))
            + "}"
        )
    return default.replace("approved=date,", "approved=datetime,").replace(
        ", {})", ", {" + ",\n".join(records) + "})"
    )


def active():
    for name, spec, original, desc in tables():
        if name == "Briefs":
            expr = briefing(original)
        elif name == "Evaluation":
            expr = original
        else:
            expr = partition(name, spec)
        yield name, spec, expr, desc
