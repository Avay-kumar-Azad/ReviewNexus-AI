"""Numbered, aggregate-only SQL reports and reusable DataFrames."""
from time import perf_counter
import json
import re
from hashlib import sha256

import pandas as pd
from database import read_connection
from .loading import BASE_DIR, OUT, transaction, require, write_json

SQL = BASE_DIR / "sql/analytics"


def install_views():
    script = (SQL / "views.sql").read_text(encoding="utf-8-sig")
    stamp = OUT / "views.json"
    with transaction(True) as conn:
        for statement in script.split(";"):
            if not statement.strip():
                continue
            name = re.search(r"CREATE VIEW public\.(rn_\w+)", statement)[1]
            require(name in ("rn_sample", "rn_complaints"), "Unknown view")
            existing = conn.execute("SELECT to_regclass(%s)", ("public."+name,)).fetchone()[0]
            if existing:
                require(stamp.exists(), "Unrecognized view collision")
            else:
                conn.execute(statement)
        definitions = conn.execute("""SELECT viewname,definition FROM pg_views
            WHERE schemaname='public' AND viewname IN ('rn_sample','rn_complaints') ORDER BY 1""").fetchall()
        digest = sha256((script+repr(definitions)).encode()).hexdigest()
        if stamp.exists():
            require(json.loads(stamp.read_text())["digest"] == digest, "View drift")
    write_json(stamp, {"digest": digest})


def catalogue():
    entries = {}
    for path in sorted(SQL.glob("0*.sql")):
        for block in path.read_text(encoding="utf-8-sig").strip().split("\n\n"):
            title, method, meaning, limit, query = block.splitlines()
            key = title.split()[1]
            require(key not in entries and query.startswith(("SELECT ", "WITH ")), "Invalid query")
            entries[key] = (title[3:], method[3:], meaning[3:], limit[3:], query)
    return entries


def metric(key, connection=None):
    if connection is None:
        with read_connection() as reader:
            return metric(key, reader)
    return pd.read_sql_query(catalogue()[key][-1], connection)


def execute(core=False):
    entries = catalogue()
    report, plans = {}, {}
    notes = ["# SQL evidence | collected sample only", ""]
    start = perf_counter()
    with read_connection() as reader:
        connected = perf_counter()
        for key, (title, method, meaning, limit, stmt) in entries.items():
            if core and int(key[1:]) > 40:
                break
            print(key,flush=True)
            tick = perf_counter()
            data = metric(key, reader)
            elapsed = perf_counter() - tick
            data.to_csv(OUT / (key+".csv"), index=False, encoding="utf-8-sig")
            report[key] = {"rows": len(data), "seconds": round(elapsed, 5)}
            if key in ("Q01","Q11","Q21","Q29","Q41","Q50"):
                plans[key] = reader.exec_driver_sql(
                    "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + stmt).scalar_one()
            notes.extend(["## "+title, "", method, "", "```sql", stmt, "```",
                          "", f"[Full result]({key}.csv) | {len(data)} rows | {elapsed:.4f} seconds",
                          "", "```", data.head(3).to_string(index=False), "```", meaning, limit, ""])
    timing = {"queries": report, "connection_seconds": connected-start,
              "service_seconds": perf_counter()-start}
    write_json(OUT / "sql_timing.json", timing)
    write_json(OUT / "plans.json", plans)
    (OUT / "sql_results.md").write_text("\n".join(notes), encoding="utf8")
    return len(report)
