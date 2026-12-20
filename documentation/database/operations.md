# Local PostgreSQL operations

> **Research reference only.** These procedures describe the separate research environment. Private inputs, live services and historical validation outputs are absent. Use the [standalone demo](../../README.md) in this release. Do not run setup, loading, account or publishing workflows against an existing installation.

The [manual pgAdmin runbook](pgadmin.md) covers initial setup. The local
reviewnexus_db already exists. Do not replay setup or seed scripts against
this verified database. The [schema dictionary](dictionary.md) describes
all 70 fields. See [architecture](dictionary.md) for 3NF dependencies,
cardinalities, deliberate exceptions, index costs and the Day 5 mapping.

## Python connection

Use the existing .venv with SQLAlchemy and psycopg 3. Keep DB_HOST, DB_PORT,
DB_NAME, DB_USER and DB_PASSWORD in the ignored .env or environment. The
application gives explicit environment variables precedence. Use localhost,
127.0.0.1 or ::1, port 5432 and reviewnexus_db. Supply the actual password
privately, without URL encoding. Do not print configuration or engine URLs.

Importing database creates no connection. The first get_engine call builds a
cached pool. URL.create handles special characters. Pool limits are five
connections with three overflow slots per process. Connect and checkout
timeouts are five seconds. Connections are checked on checkout, recycled
after 1,800 seconds and use a 15-second statement timeout. Each read_connection
scope opens a repeatable-read, read-only transaction, verifies its mode,
rolls back and returns the connection on exit. Call close_pool after all
readers finish at process shutdown. Restart after rotating credentials.

```python
from database import health, query

status = health()
rows = query(
    "SELECT platform_name FROM public.platforms WHERE platform_name = :name",
    {"name": "Amazon"},
)
```

Accept only trusted SQL text. Bind values with named parameters. Never accept
SQL or identifiers from a browser. Use static allowlists for selectable fields.
Read-only mode protects these transactions. It cannot replace a server role
with minimal privileges. Keep the administrator separate from the application
and use curated aggregate views with a dedicated read-only reporting role.
No role grants were made. Do not log query parameters, user content, password
hashes, connection strings or exception traces containing private details.

## Reproduce verification

Run from the project root in PowerShell. Check exit codes at each step.

```powershell
.\.venv\Scripts\python.exe scripts/check_database_readiness.py
.\.venv\Scripts\python.exe scripts/verify_database.py
.\.venv\Scripts\python.exe -m pytest tests/test_database.py -q -o cache_dir=reports/etl/.pytest_cache
$env:REVIEWNEXUS_LIVE_TESTS = '1'
.\.venv\Scripts\python.exe -m pytest tests/test_database_live.py -q -o cache_dir=reports/etl/.pytest_cache
.\.venv\Scripts\python.exe -m pytest -q -o cache_dir=reports/etl/.pytest_cache --junitxml=reports/database/tests.xml
.\.venv\Scripts\python.exe scripts/render_database_summary.py
Remove-Item Env:REVIEWNEXUS_LIVE_TESTS
```

The readiness probe uses psycopg to inspect the maintenance and target
databases. The SQLAlchemy verifier reads the target only. It compares the
catalog to schema_contract.json, a reviewed PostgreSQL 18 snapshot containing
definitions and normalized hashes of SQL 02–04. Each columns entry holds the
table, ordinal, name, formatted type, required flag, identity mode, default
and collation. Constraints record table, type, definition, validated and
enforced flags. Indexes record table, primary, unique, valid, ready and DDL.
All three reference sets are compared with script 03. No private rows are
written to reports. The Day 6 empty-table test must be revisited before any
future approved load. Do not silently replace the contract after drift.
The three live tests are opt-in. With the flag unset they skip explicitly.
Reports and test XML stay under ignored reports/database/.

## Troubleshooting

- **25P02 on 2026-12-18.** The log recorded script 02 refusing existing
  objects at 14:01:49, then script 03 encountering an aborted transaction
  at 14:01:58. A shared failed transaction is the likely cause. Session IDs
  were unavailable. The user rolled back successfully, retained all twelve
  tables, then completed seed and index setup in pgAdmin. Script 03 required
  no change. All 21 values and ten additional indexes now match.
- **Recovery.** Stop on the first error and retain the first SQLSTATE.
  In the failed pgAdmin session roll back the failed transaction, then open
  a fresh Query Tool on the correct database. Inspect objects and health
  before deciding which pending action needs manual approval. Never repeat
  database or table creation on an existing schema.
- **Connection failures.** Check the Windows PostgreSQL service, port, database,
  password and environment overrides privately. Confirm access with the
  readiness probe. Restart after changing settings. Share only safe error codes.
- **Drift or count mismatch.** Inspect scripts 05–07 and the local JSON report.
  Check server major version, catalog formatting, role visibility and reviewed
  SQL changes. Stop for review before any migration. Never reset tables to
  make a check pass.
