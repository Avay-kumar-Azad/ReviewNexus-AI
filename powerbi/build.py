"""Reproducible Import model. Run as python -m powerbi.build from the repository root."""

import json, uuid, hashlib
from pathlib import Path

BASE = Path(__file__).resolve().parent
PRIVATE = BASE.parent / "reports/phase3"
PROJECT = BASE / "project"
NAME = "ReviewNexus_AI"
REPORT = PROJECT / (NAME + ".Report")
MODEL = PROJECT / (NAME + ".SemanticModel")


def write(p, v):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        (v if isinstance(v, str) else json.dumps(v, indent=2, ensure_ascii=False))
        + "\n",
        encoding="utf8",
    )


def uid(s):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "reviewnexus/" + s))


def tag(s):
    return hashlib.sha256(s.encode()).hexdigest()[:20]


def quote(x):
    return '"' + x.replace('"', '""') + '"'


# UTF-8 hex keys keep Power BI's case-insensitive comparison from merging distinct source codes.
KEY = "platform||':'||encode(convert_to(product,'UTF8'),'hex')"
QUERIES = {
    "Reviews": (
        """select s.review_id as review_key, """
        + KEY
        + """ as product_key, platform,category,b.brand_id as brand_key,
review_date as observed,rating,sentiment as proxy,predicted_sentiment as prediction
from public.rn_sample s left join public.brands b on b.brand_name=s.brand
left join (select distinct on (review_id) review_id,predicted_sentiment
from public.sentiment_results where model_version='PUBLICATION_MODEL_UNSET'
order by review_id,predicted_at desc,result_id desc) m using(review_id)""",
        "review_key product_key platform category brand_key:i observed:d rating:i proxy prediction",
        "One accepted review with its latest Phase 1 prediction",
    ),
    "Products": (
        "select "
        + KEY
        + " product_key, platform||' / '||product||' ['||encode(convert_to(product,'UTF8'),'hex')||']' product_label from (select distinct platform,product from public.rn_sample) p",
        "product_key product_label",
        "Platform-specific product, including a case-safe code",
    ),
    "Platforms": (
        "select platform_name platform from public.platforms",
        "platform",
        "One marketplace",
    ),
    "Categories": (
        "select category_name category from public.categories",
        "category",
        "Normalized product category",
    ),
    "Brands": (
        "select brand_id brand_key, brand_name||' ['||brand_id||']' brand_label from public.brands",
        "brand_key:i brand_label",
        "Known brand, keyed by database identity",
    ),
    "Calendar": (
        """select dt::date as day,to_char(dt,'YYYY-MM') as period,extract(year from dt)::int as yr
from generate_series((select date_trunc('year',min(review_date)) from public.reviews),
(select date_trunc('year',max(review_date))+interval '1 year - 1 day' from public.reviews),interval '1 day') dt""",
        "day:d period yr:i",
        "Continuous daily calendar covering whole observed years",
    ),
    "Issues": (
        "select complaint_name issue from public.complaint_categories",
        "issue",
        "One heuristic topic",
    ),
    "Associations": (
        "select review_id as review_key,issue from public.rn_complaints",
        "review_key issue",
        "One review and issue pair",
    ),
    "Threshold": (
        "select unnest(array[10,20,30,50,100,200]) as minimum",
        "minimum:i",
        "Disconnected product volume choice",
    ),
}
REL = [
    ("Reviews", k, t, c)
    for k, t, c in [
        ("platform", "Platforms", "platform"),
        ("category", "Categories", "category"),
        ("brand_key", "Brands", "brand_key"),
        ("observed", "Calendar", "day"),
        ("product_key", "Products", "product_key"),
    ]
] + [
    ("Associations", "review_key", "Reviews", "review_key"),
    ("Associations", "issue", "Issues", "issue"),
]
TYPES = {
    "i": ("int64", "Int64.Type"),
    "d": ("dateTime", "type date"),
    "s": ("string", "type text"),
    "f": ("double", "type number"),
}


def fields(spec):
    return {
        x.split(":")[0]: TYPES[x.split(":")[1] if ":" in x else "s"]
        for x in spec.split()
    }


def source(sql, spec):
    pairs = ", ".join(
        "{" + quote(k) + ", " + v[1] + "}" for k, v in fields(spec).items()
    )
    body = quote(sql.replace("\n", " "))
    final = "Table.TransformColumnTypes(Rows, {" + pairs + "})"
    if "rating:i" in spec:
        final = 'Table.TransformColumns(Typed, {{"rating", each if List.Contains({1,2,3,4,5}, _) then _ else error "Invalid rating", Int64.Type}})'
    return (
        "let\n    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false]),\n    Rows = Value.NativeQuery(Database, "
        + body
        + ", null, [EnableFolding=true]),\n    Typed = Table.TransformColumnTypes(Rows, {"
        + pairs
        + "})\nin\n    "
        + (final if "rating:i" in spec else "Typed")
    )


def tables():
    for t, (sql, spec, desc) in QUERIES.items():
        yield t, spec, source(sql, spec), desc
    yield (
        "Evaluation",
        "accuracy:f macro_f1:f neutral_f1:f baseline:f",
        "#table(type table [accuracy=number, macro_f1=number, neutral_f1=number, baseline=number], {})",
        "Empty evaluation schema for an independently authorized study",
    )
    yield (
        "Briefs",
        "approved:d topic summary findings risks opportunities recommendations evidence scope generator",
        "#table(type table [approved=date,topic=text,summary=text,findings=text,risks=text,opportunities=text,recommendations=text,evidence=text,scope=text,generator=text], {})",
        "Empty release boundary. No approved public brief source exists",
    )


DAX = {}


def add(folder, name, expr, fmt="#,0"):
    DAX[name] = dict(name=name, expression=expr, displayFolder=folder, formatString=fmt)


P = "0.00%"
N = "0.00"


def measures():
    def count(n, e, f="#,0"):
        add("Overview", n, e, f)

    count("Total Reviews", "COUNTROWS('Reviews')")
    for name, col in [
        ("Products", "product_key"),
        ("Platforms", "platform"),
        ("Categories", "category"),
    ]:
        count("Total " + name, f"DISTINCTCOUNT('Reviews'[{col}])")
    count("Known Brands", "DISTINCTCOUNTNOBLANK('Reviews'[brand_key])")
    count("Average Rating", "AVERAGE('Reviews'[rating])", N)
    for name, cond, label in [
        ("Satisfied", ">= 4", "Customer Satisfaction"),
        ("Dissatisfied", "<= 2", "Dissatisfaction"),
    ]:
        count(
            name + " Reviews",
            f"CALCULATE([Total Reviews], KEEPFILTERS('Reviews'[rating] {cond}))",
        )
        count(label + " Percentage", f"DIVIDE([{name} Reviews],[Total Reviews])", P)
    count(
        "Review Share Percentage",
        "DIVIDE([Total Reviews], CALCULATE([Total Reviews], ALLSELECTED()))",
        P,
    )
    add("Sentiment", "Predicted Reviews", "COUNTA('Reviews'[prediction])")
    for sentiment in ["Positive", "Neutral", "Negative"]:
        for key, label, den in [
            ("proxy", sentiment + " Rating Proxy", "Total Reviews"),
            ("prediction", "ML " + sentiment, "Predicted Reviews"),
        ]:
            add(
                "Sentiment",
                label + " Reviews",
                f"""CALCULATE([Total Reviews], KEEPFILTERS('Reviews'[{key}] = "{sentiment}"))""",
            )
            add(
                "Sentiment",
                label + " Percentage",
                f"DIVIDE([{label} Reviews],[{den}])",
                P,
            )
    add(
        "Sentiment",
        "Prediction Coverage Percentage",
        "DIVIDE([Predicted Reviews],[Total Reviews])",
        P,
    )
    add(
        "Sentiment",
        "Rating Proxy and Prediction Agreement",
        """DIVIDE(COUNTROWS(FILTER('Reviews','Reviews'[proxy]='Reviews'[prediction])),[Predicted Reviews])""",
        P,
    )
    for p in ["Amazon", "Flipkart"]:
        for name, base, fmt in [
            ("Reviews", "Total Reviews", "#,0"),
            ("Average Rating", "Average Rating", N),
            ("Satisfaction Percentage", "Customer Satisfaction Percentage", P),
        ]:
            add(
                "Markets",
                p + " " + name,
                f"""CALCULATE([{base}],KEEPFILTERS('Platforms'[platform]="{p}"))""",
                fmt,
            )
    add(
        "Markets",
        "Satisfaction Difference in Percentage Points",
        "IF([Amazon Reviews]>0 && [Flipkart Reviews]>0,100*([Amazon Satisfaction Percentage]-[Flipkart Satisfaction Percentage]))",
        N,
    )
    add("Products", "Minimum Reviews", "SELECTEDVALUE('Threshold'[minimum],10)")
    add(
        "Products",
        "Product Review Count",
        "IF([Total Reviews]>=[Minimum Reviews],[Total Reviews])",
    )
    for name, base, fmt in [
        ("Eligible Satisfaction", "Customer Satisfaction Percentage", P),
        ("Eligible Rating", "Average Rating", N),
        ("Eligible Complaint Rate", "Detected Complaint Rate", P),
    ]:
        add("Products", name, f"IF([Product Review Count]>0,[{base}])", fmt)
    for name, col in [
        ("Product", "'Products'[product_label]"),
        ("Category", "'Categories'[category]"),
    ]:
        add(
            "Products",
            name + " Satisfaction Rank",
            f"IF(ISINSCOPE({col}) && [Product Review Count]>0,RANKX(FILTER(ALLSELECTED({col}),[Product Review Count]>0),[Customer Satisfaction Percentage],,DESC,Dense))",
        )

    def issue(n, e, f="#,0"):
        add("Complaints", n, e, f)

    issue(
        "Complaint-Flagged Reviews",
        "COALESCE(DISTINCTCOUNT('Associations'[review_key]),0)",
    )
    issue("Complaint Associations", "COUNTROWS('Associations')")
    issue(
        "Detected Complaint Rate",
        "DIVIDE([Complaint-Flagged Reviews],[Total Reviews])",
        P,
    )
    issue(
        "Complaint Association Share",
        "DIVIDE([Complaint Associations],CALCULATE([Complaint Associations],ALLSELECTED('Issues')))",
        P,
    )
    issue(
        "Reviews With Multiple Complaints",
        """SUMX(VALUES('Associations'[review_key]),IF([Complaint Associations]>1,1,0))""",
    )
    issue(
        "Complaint Category Rank",
        """IF(ISINSCOPE('Issues'[issue]),RANKX(ALLSELECTED('Issues'[issue]),[Complaint Associations],,DESC,Dense))""",
    )
    issue(
        "Cumulative Complaint Associations",
        """VAR CurrentCount = [Complaint Associations] RETURN SUMX(FILTER(ALLSELECTED('Issues'[issue]),[Complaint Associations]>=CurrentCount),[Complaint Associations])""",
    )
    issue(
        "Cumulative Complaint Percentage",
        "DIVIDE([Cumulative Complaint Associations],CALCULATE([Complaint Associations],ALLSELECTED('Issues')))",
        P,
    )
    add("Coverage", "Dated Reviews", "COUNT('Reviews'[observed])")
    add(
        "Coverage",
        "Date Coverage Percentage",
        "DIVIDE([Dated Reviews],[Total Reviews])",
        P,
    )
    add(
        "Coverage",
        "Monthly Review Count",
        "IF(ISINSCOPE('Calendar'[period]),[Dated Reviews])",
    )
    add(
        "Coverage",
        "Previous Month Reviews",
        """CALCULATE([Dated Reviews],DATEADD('Calendar'[day],-1,MONTH))""",
    )
    add(
        "Coverage",
        "Monthly Review Change",
        "IF([Previous Month Reviews]>0 && [Monthly Review Count]>0,[Monthly Review Count]-[Previous Month Reviews])",
    )
    add(
        "Coverage",
        "Missing Brand Reviews",
        "CALCULATE([Total Reviews],KEEPFILTERS(ISBLANK('Reviews'[brand_key])))",
    )
    add(
        "Coverage",
        "Missing Brand Percentage",
        "DIVIDE([Missing Brand Reviews],[Total Reviews])",
        P,
    )
    add(
        "Coverage",
        "Dated Complaint Rate",
        "CALCULATE([Detected Complaint Rate],KEEPFILTERS(NOT ISBLANK('Reviews'[observed])))",
        P,
    )
    for title, key in [
        ("Held-Out Accuracy", "accuracy"),
        ("Held-Out Macro F1", "macro_f1"),
        ("Neutral-Class F1", "neutral_f1"),
        ("Majority Baseline Accuracy", "baseline"),
    ]:
        add("Model", title, f"MAX('Evaluation'[{key}])", P)
    add(
        "Model",
        "Latest Approved AI Insight Date",
        "MAX('Briefs'[approved])",
        "yyyy-mm-dd",
    )
    add(
        "Model",
        "Insight Status",
        """COALESCE(SELECTEDVALUE('Briefs'[summary]),"No approved brief · refresh only")""",
        "",
    )
    add("Coverage", "Sample Reviews", "CALCULATE([Total Reviews],ALL())")


measures()


def build_model():
    metadata = []
    dictionary = [
        "# Import data dictionary",
        "Each SQL file is a read-only native query on the existing schema. Each .m file names the equivalent import partition. Types use the Tabular model convention. Null dates and brands are retained.",
    ]
    for t, spec, m, desc in tables():
        cols = []
        for name, (dtype, _) in fields(spec).items():
            col = dict(name=name, dataType=dtype, sourceColumn=name, summarizeBy="none")
            if name in ("review_key", "brand_key", "product_key"):
                col["isHidden"] = True
            if dtype == "dateTime":
                col["formatString"] = "yyyy-MM-dd"
            if t == "Calendar" and name == "day":
                col["isKey"] = True
            cols.append(col)
        obj = dict(
            name=t,
            columns=cols,
            partitions=[
                dict(name=t, mode="import", source=dict(type="m", expression=m))
            ],
        )
        if t == "Calendar":
            obj["dataCategory"] = "Time"
        if t == "Reviews":
            obj["measures"] = list(DAX.values())
        metadata.append(obj)
        write(BASE / "power_query" / f"{t}.m", m)
        if t in QUERIES:
            write(BASE / "sql" / f"{t}.sql", QUERIES[t][0])
        dictionary.extend(
            [
                "",
                f"## {t}",
                desc + ".",
                "",
                ", ".join(x["name"] + " (" + x["dataType"] + ")" for x in cols),
            ]
        )
    relations = [
        dict(
            name=uid(a + b),
            fromTable=a,
            fromColumn=b,
            toTable=c,
            toColumn=d,
            fromCardinality="many",
            toCardinality="one",
            crossFilteringBehavior="oneDirection",
            isActive=True,
        )
        for a, b, c, d in REL
    ]
    dictionary.extend(
        [
            "",
            "## Active filters",
            "One side to many only. No issue filter flows back into reviews. The rate denominator is eligible reviews in the product, date and marketplace context. Unknown dates have no monthly allocation.",
            "",
        ]
        + [f"- {c}.{d} → {a}.{b}" for a, b, c, d in REL]
    )
    params = []
    for k, v in [("ServerName", "localhost:5432"), ("DatabaseName", "reviewnexus_db")]:
        exp = (
            quote(v)
            + ' meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'
        )
        params.append(dict(name=k, kind="m", expression=exp))
        write(BASE / "power_query" / f"{k}.m", exp)
    write(
        MODEL / "model.bim",
        dict(
            name=NAME,
            compatibilityLevel=1600,
            model=dict(
                culture="en-US",
                defaultPowerBIDataSourceVersion="powerBI_V3",
                sourceQueryCulture="en-US",
                tables=metadata,
                relationships=relations,
                expressions=params,
            ),
        ),
    )
    write(BASE / "documentation/dictionary.md", "\n".join(dictionary))
    write(
        BASE / "dax/catalogue.md",
        "# Measures by display folder\n\nRatios return blank on zero denominators. Prediction proportions use scored rows. Ranks compare selected groups meeting the threshold. Dates filter observed rows only. The model scores are independent of sample filters.\n\n"
        + "\n\n".join(
            "### "
            + x["displayFolder"]
            + " / "
            + k
            + "\n\n```dax\n"
            + x["expression"]
            + "\n```"
            for k, x in DAX.items()
        ),
    )
    write(
        BASE / "dax/check.dax",
        "EVALUATE ROW(\n" + ",\n".join(quote(k) + ", [" + k + "]" for k in DAX) + "\n)",
    )
