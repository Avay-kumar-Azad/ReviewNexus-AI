"""Inspect only local PostgreSQL catalogs. Never print exceptions or credentials."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
TARGET = "reviewnexus_db"


def inspect_database():
    load_dotenv(ROOT / ".env")
    report = {"checked_utc": datetime.now(timezone.utc).isoformat(),
              "database": TARGET, "authenticated": False, "exists": None}
    if (os.getenv("DB_HOST") not in ("localhost", "127.0.0.1") or
            os.getenv("DB_NAME") != TARGET or os.getenv("DB_PORT") != "5432"
            or not os.getenv("DB_USER")):
        return dict(report, status="invalid_local_configuration")
    for dbname in ("postgres", TARGET):
        try:
            with psycopg.connect(host=os.environ["DB_HOST"], port=5432,
                                 dbname=dbname, user=os.environ["DB_USER"],
                                 password=os.getenv("DB_PASSWORD") or None,
                                 connect_timeout=5, autocommit=True,
                                 options="-c default_transaction_read_only=on -c statement_timeout=5000") as conn:
                version, readonly, encoding = conn.execute(
                    "SELECT current_setting('server_version'), "
                    "current_setting('transaction_read_only'), current_setting('server_encoding')"
                ).fetchone()
                if readonly != "on":
                    return dict(report, status="read_only_required")
                report.update(server_version=version, authenticated=True)
                if dbname == "postgres":
                    report["exists"] = conn.execute(
                        "SELECT EXISTS (SELECT FROM pg_database WHERE datname = %s)", (TARGET,)
                    ).fetchone()[0]
                    if not report["exists"]:
                        return dict(report, status="database_absent")
                    continue
                relations = conn.execute("""
                    SELECT n.nspname, c.relname, c.relkind::text
                    FROM pg_class c JOIN pg_namespace n ON c.relnamespace=n.oid
                    WHERE n.nspname !~ '^pg_' AND n.nspname <> 'information_schema'
                    ORDER BY 1,2
                """).fetchall()
                routines = conn.execute("""
                    SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
                    WHERE n.nspname !~ '^pg_' AND n.nspname <> 'information_schema'
                """).fetchone()[0]
                return dict(report, status="objects_present" if relations or routines else "empty",
                            exists=True, encoding=encoding, relations=relations, routines=routines)
        except psycopg.Error as exc:
            if "no password supplied" in str(exc):
                return dict(report, status="missing_password")
            if dbname == "postgres" and exc.sqlstate in ("42501", "3D000"):
                continue
            return dict(report, status="connection_failed", sqlstate=exc.sqlstate)
    return report


if __name__ == "__main__":
    result = inspect_database()
    output = ROOT / "reports/database/connection.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print({key: value for key, value in result.items() if key != "relations"})
    raise SystemExit(0 if result["status"] in ("empty", "database_absent", "objects_present") else 1)
