"""Insert-only dimension and observation loading with exact tuple checks."""
from collections import Counter
from contextlib import contextmanager
from decimal import Decimal
import json
from time import perf_counter

import pandas as pd
import psycopg
from psycopg import sql

from config import BASE_DIR, REPORTS_DIR, database_settings
from services.etl.final_datasets import (load_export, protected_files, verify_hash,
                                         source_ids, reconcile, write_json)
from services.etl.postgres_validation import validate_staging
from services.logger_service import get_logger
from scripts.verify_database import verify

OUT = REPORTS_DIR / "phase1"
OUT.mkdir(parents=True, exist_ok=True)
LOG = get_logger("LocalLoad")
COLUMNS = {
    "brands": "brand_name",
    "customers": "platform_id source_customer_id",
    "products": ("platform_id source_product_id product_name category_id brand_id source_category "
                 "store product_average_rating product_rating_count product_categories metadata_matched"),
    "reviews": ("review_id platform_id source_product_id source_customer_id product_asin review_title "
                "review_text rating review_date review_timestamp helpful_votes verified_purchase "
                "observed_price sentiment sentiment_label_source"),
    "sentiment_results": "review_id model_name model_version predicted_sentiment",
    "review_complaints": "review_id complaint_category_id detection_method",
}
RECONSTRUCT = """
SELECT r.review_id, f.platform_name, p.source_product_id, r.product_asin, p.product_name,
       b.brand_name, c.category_name, p.source_category, u.source_customer_id,
       r.review_title, r.review_text, r.rating, r.review_date, r.review_timestamp,
       r.helpful_votes, r.verified_purchase, r.observed_price, p.store,
       p.product_average_rating, p.product_rating_count, p.product_categories,
       p.metadata_matched, r.sentiment, r.sentiment_label_source
FROM public.reviews r
JOIN public.products p USING (platform_id, source_product_id)
JOIN public.platforms f USING (platform_id)
JOIN public.categories c USING (category_id)
LEFT JOIN public.brands b USING (brand_id)
LEFT JOIN public.customers u ON u.platform_id=r.platform_id
 AND u.source_customer_id=r.source_customer_id
"""


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def source():
    folder = REPORTS_DIR / "etl/final"
    manifest = json.loads((folder / "dataset_manifest.json").read_text())
    require(manifest["encoding"] == "utf-8-sig" and manifest["null_token"] == r"\N", "CSV contract")
    require(protected_files() == manifest["protected_sha256"], "Protected files changed")
    frames = {}
    for name, item in manifest["datasets"].items():
        path = BASE_DIR / item["path"]
        verify_hash(path, item["sha256"])
        frames[name] = load_export(path, item["types"])
        verify_hash(path, item["sha256"])
    rejected = pd.read_csv(BASE_DIR / "data/processed/rejected/rejected_reviews.csv",
                           dtype="string", keep_default_na=False)
    result = reconcile(frames, rejected, source_ids())
    saved = json.loads((folder / "reconciliation.json").read_text())
    require(all(saved[k] == v for k, v in result.items()), "Day 5 reconciliation drift")
    data = frames["combined"]
    validate_staging(data)
    return data


def tuples(data):
    clean = data.astype(object).where(data.notna(), None)
    for row in clean.itertuples(index=False, name=None):
        yield tuple(Decimal(str(v)) if isinstance(v, float) else
                    v.date() if isinstance(v, pd.Timestamp) else v for v in row)


@contextmanager
def transaction(apply):
    settings = database_settings()
    settings["dbname"] = settings.pop("database")
    settings["user"] = settings.pop("username")
    with psycopg.connect(**settings, connect_timeout=5 if apply else 30, application_name="ReviewNexusPhase1",
                         options="-c lock_timeout=5000 -c statement_timeout=90000") as conn:
        conn.read_only = not apply
        conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
        require(conn.execute("SELECT current_database(), current_setting('transaction_read_only')"
                            ).fetchone() == ("reviewnexus_db", "off" if apply else "on"), "Target")
        if apply:
            require(conn.execute("SELECT pg_try_advisory_xact_lock(%s)", (711312,)).fetchone()[0],
                    "Another phase transaction is active")
        yield conn


def unique(rows, width):
    by_key = {}
    for row in rows:
        key = row[:width]
        require(key not in by_key or by_key[key] == row, "Conflicting source identity")
        by_key[key] = row
    return by_key


def pending(expected, existing, width, name):
    seen = set()
    for row in existing:
        key = row[:width]
        require(key not in seen and expected.get(key) == row, "Unexpected or conflicting " + name)
        seen.add(key)
    return [row for key, row in expected.items() if key not in seen]


def sync(conn, table, rows, width, apply, metrics):
    cols = sql.SQL(",").join(map(sql.Identifier, COLUMNS[table].split()))
    name = sql.Identifier("public", table)
    expected = unique(rows, width)
    select = sql.SQL("SELECT {} FROM {}").format(cols, name)
    missing = pending(expected, conn.execute(select), width, table)
    start = perf_counter()
    batches = 0
    if apply and missing:
        statement = sql.SQL("COPY {} ({}) FROM STDIN").format(name, cols)
        with conn.cursor() as cursor:
            for i in range(0, len(missing), 1000):
                with cursor.copy(statement) as stream:
                    for row in missing[i:i+1000]:
                        stream.write_row(row)
                batches += 1
                if batches % 10 == 0:
                    LOG.info("%s batches completed: %s", table, batches)
        require(not pending(expected, conn.execute(select), width, table), "Post-load mismatch")
    metrics[table] = dict(total=len(expected), pending_before=len(missing), batches=batches,
                          insert_and_check_seconds=round(perf_counter()-start, 4))
    LOG.info("%s expected=%d pending=%d", table, len(expected), len(missing))


def load_rows(conn, data, apply):
    rows = list(tuples(data))
    metrics = {}
    platforms = dict(conn.execute("SELECT platform_name,platform_id FROM public.platforms").fetchall())
    categories = dict(conn.execute("SELECT category_name,category_id FROM public.categories").fetchall())
    sync(conn, "brands", ((r[5],) for r in rows if r[5] is not None), 1, apply, metrics)
    brands = dict(conn.execute("SELECT brand_name,brand_id FROM public.brands").fetchall())
    if not apply:
        for i, r in enumerate(rows):
            if r[5] is not None:
                brands.setdefault(r[5], -i-1)  # dry-run-only placeholders, never persisted
    sync(conn, "customers", ((platforms[r[1]], r[8]) for r in rows if r[8] is not None),
         2, apply, metrics)
    products = ((platforms[r[1]], r[2], r[4], categories[r[6]],
                 brands[r[5]] if r[5] is not None else None, r[7], *r[17:22]) for r in rows)
    sync(conn, "products", products, 2, apply, metrics)
    reviews = ((r[0], platforms[r[1]], r[2], r[8], r[3], *r[9:17], *r[22:]) for r in rows)
    sync(conn, "reviews", reviews, 1, apply, metrics)
    expected = unique(rows, 1)
    require(len(expected) == len(rows), "Duplicate review IDs")
    missing = pending(expected, conn.execute(RECONSTRUCT), 1, "24-column reconstruction")
    require(len(missing) == metrics["reviews"]["pending_before"] * (not apply), "Orphan or missing review")
    metrics["matched_fields"] = 24
    metrics["matched_rows"] = len(rows)-len(missing)
    metrics["platforms"] = dict(conn.execute("""SELECT p.platform_name,count(*) FROM public.reviews r
        JOIN public.platforms p USING(platform_id) GROUP BY 1""").fetchall())
    metrics["sentiment"] = dict(conn.execute("SELECT sentiment,count(*) FROM public.reviews GROUP BY 1").fetchall())
    if not missing:
        require(metrics["platforms"] == Counter(data.platform) and
                metrics["sentiment"] == Counter(data.sentiment), "Unexpected distribution")
    return metrics


def run(apply=False):
    started = perf_counter()
    require(verify(mode="loading")["passed"], "Schema or reference drift")
    data = source()
    modes = ["dry_run", "load", "readback"] if apply else ["dry_run"]
    report = {}
    for mode in modes:
        tick = perf_counter()
        with transaction(mode == "load") as conn:
            result = load_rows(conn, data, mode == "load")
            if mode == "readback":
                require(result["matched_rows"] == len(data), "Incomplete publication")
        report[mode] = result
        result["seconds"] = round(perf_counter()-tick, 4)
        write_json(OUT / (mode + ".json"), result)
    report["seconds"] = round(perf_counter()-started, 4)
    if apply:
        write_json(OUT / ("initial_load.json" if not (OUT / "initial_load.json").exists()
                          else "repeat_load.json"), report)
    return report
