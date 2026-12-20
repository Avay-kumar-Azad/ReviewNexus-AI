"""Read-only Day 6 verification. Never apply DDL or load application rows."""

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import DATABASE_NAME
from database import close_pool, read_connection
from services.exceptions import ReviewNexusError

CONTRACT = ROOT / "documentation/database/schema_contract.json"
REPORT = ROOT / "reports/database/schema_verification.json"
SQL = ROOT / "sql"
REFERENCES = {"platforms": "platform_name", "categories": "category_name",
              "complaint_categories": "complaint_name"}

CATALOG = {
    "tables": """
        SELECT n.nspname, c.relname, c.relkind::text
        FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname !~ '^pg_' AND n.nspname <> 'information_schema'
          AND c.relkind IN ('r','p','f')""",
    "columns": """
        SELECT c.relname, a.attnum, a.attname, format_type(a.atttypid,a.atttypmod),
               a.attnotnull, a.attidentity::text, pg_get_expr(d.adbin,d.adrelid), co.collname
        FROM pg_attribute a JOIN pg_class c ON c.oid=a.attrelid
        LEFT JOIN pg_attrdef d ON d.adrelid=a.attrelid AND d.adnum=a.attnum
        LEFT JOIN pg_collation co ON co.oid=a.attcollation
        WHERE c.relnamespace='public'::regnamespace AND c.relkind='r'
          AND a.attnum>0 AND NOT a.attisdropped""",
    "constraints": """
        SELECT c.relname, k.contype::text, pg_get_constraintdef(k.oid),
               k.convalidated, k.conenforced
        FROM pg_constraint k JOIN pg_class c ON c.oid=k.conrelid
        WHERE c.relnamespace='public'::regnamespace""",
    "indexes": """
        SELECT t.relname, i.indisprimary, i.indisunique, i.indisvalid,
               i.indisready, pg_get_indexdef(i.indexrelid)
        FROM pg_index i JOIN pg_class t ON t.oid=i.indrelid
        WHERE t.relnamespace='public'::regnamespace""",
}


def sql_hashes():
    return {p.name: hashlib.sha256(p.read_text(encoding="utf-8-sig").encode()).hexdigest()
            for p in sorted(SQL.glob("0[234]_*.sql"))}


def snapshot(conn):
    return {key: sorted([list(row) for row in conn.execute(text(stmt))])
            for key, stmt in CATALOG.items()}


def expected_references():
    seed = (SQL / "03_seed_reference_data.sql").read_text(encoding="ascii")
    groups = {}
    for table, column in REFERENCES.items():
        body = seed.split(f"INSERT INTO public.{table} ({column}) VALUES")[1].split("ON CONFLICT")[0]
        groups[table] = sorted(re.findall(r"\('([^']+)'\)", body))
    return groups


def compare(live, contract):
    return [section for section in CATALOG if live[section] != contract[section]]


def verify(mode="day6"):
    if mode not in ("day6", "loading", "populated"):
        raise ValueError("Invalid verification mode")
    allowed = {"brands","products","customers","reviews","review_complaints","sentiment_results"}
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    with read_connection() as conn:
        info = dict(conn.execute(text("""
            SELECT current_database() AS database, current_setting('server_version') AS version,
                   current_setting('server_encoding') AS encoding,
                   current_setting('transaction_read_only') AS read_only,
                   (SELECT count(*) FROM information_schema.columns
                    JOIN information_schema.tables USING (table_schema,table_name,table_catalog)
                    WHERE table_schema='public' AND table_type='BASE TABLE') AS visible_columns
        """)).mappings().one())
        live = snapshot(conn)
        errors = compare(live, contract)
        if sql_hashes() != contract["sql_sha256"]:
            errors.append("SQL files changed since contract review")
        if (info["database"] != DATABASE_NAME or not info["version"].startswith("18.")
                or info["encoding"] != "UTF8" or info["visible_columns"] != 70):
            errors.append("database settings or visibility")
        counts, matches = {}, {}
        if not errors:
            expected = expected_references()
            for _, table, _ in contract["tables"]:
                if not re.fullmatch("[a-z_]+", table):
                    raise ValueError("Invalid catalog identifier")
                counts[table] = conn.scalar(text(f'SELECT count(*) FROM public."{table}"'))
                if table in REFERENCES:
                    col = REFERENCES[table]
                    values = conn.scalars(text(f'SELECT "{col}" FROM public."{table}"')).all()
                    matches[table] = sorted(values) == expected[table]
                    if not matches[table]:
                        errors.append("reference mismatch " + table)
                elif counts[table] and (mode == "day6" or table not in allowed):
                    errors.append("unexpected rows " + table)
        if mode == "populated" and not errors:
            from services.phase1.loading import source, transaction, load_rows
            data = source()
            with transaction(False) as reader:
                check = load_rows(reader, data, False)
            if check["matched_rows"] != len(data) or any(check[t]["pending_before"] for t in
                    ("brands","products","customers","reviews")):
                errors.append("incomplete source mapping")
        children = {row[0] for row in live["constraints"] if row[1] == "f"}
        constraints = Counter(row[1] for row in live["constraints"])
        report = {
            **info, "mode": mode, "checked_utc": datetime.now(timezone.utc).isoformat(),
            "tables": len(live["tables"]), "columns": len(live["columns"]),
            "identities": sum(bool(row[5]) for row in live["columns"]),
            "constraint_counts": dict(constraints), "total_constraints": sum(constraints.values()),
            "validated_enforced": all(r[3] and r[4] for r in live["constraints"]),
            "indexes": len(live["indexes"]),
            "additional_indexes": sum(not r[2] for r in live["indexes"]),
            "valid_ready": all(r[3] and r[4] for r in live["indexes"]),
            "row_counts": counts, "reference_matches": matches,
            "empty_fk_children": all(counts.get(name) == 0 for name in children),
            "errors": errors, "passed": not errors,
        }
        return report


def main():
    try:
        report = verify("populated" if "--populated" in sys.argv else "day6")
        REPORT.parent.mkdir(exist_ok=True, parents=True)
        (REPORT if report["mode"] == "day6" else REPORT.with_name("populated.json")).write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(report)
        return 0 if report["passed"] else 1
    except (ReviewNexusError, ValueError, OSError, IndexError, KeyError):
        print("Verification failed. Check configuration, connection and contract files.")
        return 1
    finally:
        close_pool()


if __name__ == "__main__":
    sys.exit(main())
