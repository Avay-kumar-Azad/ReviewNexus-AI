"""Fixed SQL dimensions and session-scoped aggregate results."""

import json
from collections import OrderedDict
from pathlib import Path
from time import monotonic

import pandas as pd

import database

ROOT = Path(__file__).resolve().parents[2]
LABELS = ["Positive", "Neutral", "Negative"]
DIMS = {
    "Platform": "platform",
    "Category": "category",
    "Brand": "brand",
    "Rating": "rating",
    "Proxy": "sentiment",
    "Prediction": "prediction",
    "Month": "month",
    "Product": "platform,product,item,category,brand",
    "Agreement": "sentiment,prediction",
}
COUNTS = """count(*) reviews, count(distinct (platform,product)) products,count(distinct brand) brands,
round(avg(rating),4) average,round(100*avg((rating>=4)::int),4) satisfaction,
count(*) filter(where hits>0) flagged,sum(hits)::bigint associations,
round(100*avg((hits>0)::int),2) complaint_rate,
count(*) filter(where sentiment='Positive') positive,
count(*) filter(where sentiment='Neutral') neutral,
count(*) filter(where sentiment='Negative') negative,
count(review_date) dated"""


def evaluation():
    report = json.loads(
        (ROOT / "reports/phase1/model.json").read_text(encoding="utf-8-sig")
    )
    meta = json.loads(
        (ROOT / "models/sentiment_pipeline.json").read_text(encoding="utf-8-sig")
    )
    if report["sha256"] != meta["sha256"] or report["version"] != meta["version"]:
        raise ValueError("Model mismatch")
    return report


def performance():
    m = evaluation()
    rows = []
    for name, d in {
        **m["validation"],
        "Held-out winner": m["test"],
        "Majority baseline": m["baseline"],
    }.items():
        rows.append(
            dict(
                model=name,
                accuracy=d["accuracy"],
                precision=d["macro avg"]["precision"],
                recall=d["macro avg"]["recall"],
                macro_f1=d["macro avg"]["f1-score"],
                weighted_f1=d["weighted avg"]["f1-score"],
                training_s=d.get("fit_seconds"),
                inference_s=d.get(
                    "inference_seconds",
                    m["test_seconds"] if name == "Held-out winner" else None,
                ),
            )
        )
    return {
        "Performance": pd.DataFrame(rows),
        "Classes": pd.DataFrame([dict(label=k, **m["test"][k]) for k in m["labels"]]),
        "Confusion": pd.DataFrame(m["test"]["matrix"], columns=m["labels"]).assign(
            actual=m["labels"]
        ),
    }


def options():
    rows = database.query("""
        select 'category' kind, category_name v from public.categories
        union all select 'brand', brand_name from public.brands
        union all select 'issue', complaint_name from public.complaint_categories
        order by kind, v
    """)
    result = {"category": [], "brand": [], "issue": []}
    for row in rows:
        result[row["kind"]].append(row["v"])
    return result


def lookup(term, platform=None):
    return [
        r["item"]
        for r in database.query(
            """select f.platform_name||' / '||p.source_product_id item
    from public.products p join public.platforms f using(platform_id)
    where (:any_platform or f.platform_name=:platform) and
    strpos(lower(concat_ws(' ',p.product_name,p.source_product_id)),lower(:term))>0
    order by p.product_rating_count desc nulls last,1 limit 100""",
            dict(any_platform=not platform, platform=platform or "", term=term.strip()),
        )
    ]


def summary(filters):
    args = {
        "version": evaluation()["version"],
        "minimum": int(filters.get("minimum", 1)),
    }
    conditions = ["true"]
    for key, expr in {
        "platform": "s.platform",
        "category": "s.category",
        "brand": "s.brand",
        "rating": "s.rating",
        "sentiment": "s.sentiment",
        "prediction": "m.predicted_sentiment",
    }.items():
        if filters.get(key) is not None:
            conditions.append(expr + "=:" + key)
            args[key] = filters[key]
    if filters.get("missing_brand"):
        conditions.append("s.brand is null")
    for key, expr in {
        "issue": "exists (select 1 from public.rn_complaints c where c.review_id=s.review_id and c.issue=:issue)",
        "search": "exists (select 1 from public.reviews r where r.review_id=s.review_id and strpos(lower(r.review_text),lower(:search))>0)",
        "items": "(s.platform||' / '||s.product)=any(:items)",
        "start": "s.review_date>=:start",
        "end": "s.review_date<=:end",
    }.items():
        if filters.get(key):
            conditions.append(expr)
            args[key] = filters[key]
    sql = (
        """with matched as materialized (
    select s.review_id,s.platform,s.product,s.platform||' / '||s.product item,s.category,s.brand,s.rating,s.sentiment,
    s.review_date,to_char(s.review_date,'YYYY-MM') as month,s.hits,m.predicted_sentiment prediction
    from public.rn_sample s left join (select distinct on (review_id) review_id,predicted_sentiment from public.sentiment_results
    where model_version=:version order by review_id,predicted_at desc,result_id desc) m on m.review_id=s.review_id
    where """
        + " and ".join(conditions)
        + """), scoped as materialized (
    select * from matched where (platform,product) in
    (select platform,product from matched group by 1,2 having count(*)>=:minimum))
    """
    )
    if args["minimum"] == 1:
        sql = sql.split("), scoped as")[0].replace("with matched", "with scoped") + ") "
    parts = [
        "select 'Overall' section,to_jsonb(x) payload from (select "
        + COUNTS
        + " from scoped) x"
    ]
    grouped = COUNTS.split(" brands,")[1]
    for name, cols in DIMS.items():
        where = " where month is not null" if name == "Month" else ""
        order = "month" if name == "Month" else "reviews desc," + cols
        limit = " limit 100" if name in ("Brand", "Product") else ""
        parts.append(
            f"select '{name}',to_jsonb(x) from (select {cols},count(*) reviews,{grouped} from scoped {where} group by {cols} order by {order}{limit}) x"
        )
    parts.append("""select 'Issues',to_jsonb(x) from (select c.issue,s.category,s.platform,count(*) associations
    from scoped s join (select review_id,issue from public.rn_complaints offset 0) c using(review_id) group by 1,2,3 order by 4 desc) x""")
    data = {k: [] for k in ["Overall", *DIMS, "Issues"]}
    from sqlalchemy import text

    with database.read_connection() as conn:
        conn.exec_driver_sql("SET LOCAL statement_timeout=60000")
        conn.exec_driver_sql("SET LOCAL jit=off")
        conn.exec_driver_sql("SET LOCAL work_mem='24MB'")
        for r in conn.execute(text(sql + " union all ".join(parts)), args).mappings():
            data[r["section"]].append(r["payload"])
    return {k: pd.DataFrame(v) for k, v in data.items()}


def clear_session_cache(state):
    for name in ("_snapshot", "_snapshots", "_product_searches"):
        state.pop(name, None)


def _session_result(state, name, key, load, limit, ttl):
    """Reuse only this session's recent reads. Hits never extend freshness."""
    cache = state.setdefault(name, OrderedDict())
    now = monotonic()
    for expired in [k for k, (stamp, _) in cache.items() if now - stamp >= ttl]:
        del cache[expired]
    if key in cache:
        cache.move_to_end(key)
        return cache[key][1]
    value = load()
    cache[key] = (monotonic(), value)
    if len(cache) > limit:
        cache.popitem(last=False)
    return value


def cached_lookup(state, term, platform=None):
    key = (term.strip(), platform)
    return list(_session_result(
        state, "_product_searches", key, lambda: tuple(lookup(*key)), 8, 90
    ))


def cached(state, filters, ttl=90):
    key = json.dumps(filters, sort_keys=True, default=str)
    frames = _session_result(
        state, "_snapshots", key, lambda: summary(filters), 3, ttl
    )
    return {name: frame.copy() for name, frame in frames.items()}


def coverage():
    """Roll up product counts once, without sorting all review pairs."""
    sql = """
    with by_product as (
        select platform, product, brand, count(*) as volume,
               sum(rating) as stars, count(*) filter (where rating>=4) as satisfied,
               count(*) filter (where hits>0) as affected
        from public.rn_sample
        group by platform, product, brand
    )
    select platform, sum(volume)::bigint as reviews, count(*) as products,
           count(distinct brand) as brands, sum(affected)::bigint as flagged,
           round(sum(stars)/sum(volume),4)::float as average,
           round(100*sum(satisfied)/sum(volume),4)::float as satisfaction
    from by_product group by grouping sets ((platform),()) order by platform
    """
    with database.read_connection() as conn:
        conn.exec_driver_sql("SET LOCAL statement_timeout=60000")
        conn.exec_driver_sql("SET LOCAL work_mem='24MB'")
        frame = pd.DataFrame([dict(r) for r in conn.exec_driver_sql(sql).mappings()])
    return {
        "Overall": frame[frame.platform.isna()],
        "Platform": frame[frame.platform.notna()],
    }
