# Day 6 | Manual pgAdmin 4 checkpoint

> **Research reference only.** These procedures describe the separate research environment. Private inputs, live services and historical validation outputs are absent. Use the [standalone demo](../../README.md) in this release. Do not run setup, loading, account or publishing workflows against an existing installation.

Use the existing local PostgreSQL 18 server. Keep credentials in the ignored
project .env or the local pgAdmin password prompt. Never share them in chat.
The scripts are in `sql/`. Use a fresh Query Tool
with auto-commit enabled, no highlighted selection and no pending transaction.
Use Open File (Ctrl+O), select one file, then Execute Script (F5). Check Messages
after each script. Stop on any error. Roll back a failed transaction before
inspection. Never rerun DDL to conceal drift.

1. Open pgAdmin 4, expand Servers, connect to the existing localhost server on
   port 5432, then right-click Databases and Refresh. Check for reviewnexus_db.
2. Only if absent, right-click the maintenance database **postgres**, open
   Query Tool and run **01_create_database.sql** by itself. Refresh Databases.
   If reviewnexus_db already exists, skip 01. Do not replace it.
3. Open a new Query Tool from **reviewnexus_db**. Verify the database selector.
   Before any schema change, run the read-only inventory **05_verify_schema.sql**
   and inspect Schemas for existing relations, routines or other user objects.
   If anything already exists, stop. Ask for read-only inspection and a drift
   comparison before making changes. If access is uncertain, stop as well.
4. Only on a confirmed empty target run **02_create_tables.sql** once,
   **03_seed_reference_data.sql** and **04_create_indexes.sql** once, in order.
   Each script contains its own transaction and database guard. Only the seed
   script is intended for repeat use. Do not load customer data.
5. Run **05_verify_schema.sql**, **06_verify_constraints.sql**, then
   **07_database_health_checks.sql**. Each is read-only. If pgAdmin displays
   only the last output, select and execute each verification statement
   individually. The last file should return twelve passed rows.
6. Refresh reviewnexus_db > Schemas > public > Tables. Expected names:
   users, platforms, categories, brands, products, customers, reviews,
   sentiment_results, complaint_categories, review_complaints, ai_insights,
   analysis_history. Only platforms (2), categories (9) and complaint_categories
   (10) may contain rows. All other counts must be zero.
7. Confirm completion in chat for independent read-only catalog checks.
   On errors, report only the script name, SQLSTATE and safe error summary.

This is an initial setup runbook. The local database passed live verification on 2026-12-18. Do not replay setup. Use the [read-only checks and recovery procedure](operations.md).
