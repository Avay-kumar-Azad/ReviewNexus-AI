

> **Research reference only.** These procedures describe the separate research environment. Private inputs, live services and historical validation outputs are absent. Use the [standalone demo](../README.md) in this release. Do not run setup, loading, account or publishing workflows against an existing installation.
# ReviewNexus AI
## ETL Pipeline Implementation Plan

## 1. Objective

Build a reproducible ETL pipeline for historical
Amazon and Flipkart customer review datasets.

## 2. Extract Phase

- Load standardized source CSV files.
- Verify source checksums.
- Validate dataset schemas.
- Validate review identifiers.
- Preserve original source files.
- Record source row counts.

## 3. Transform Phase

- Validate required fields.
- Normalize whitespace and text encoding.
- Validate ratings and numeric values.
- Standardize available dates.
- Preserve unavailable source information as NULL.
- Investigate potential duplicate feedback.
- Normalize category and brand information.
- Preserve platform-specific product identifiers.
- Quarantine invalid records with rejection reasons.
- Preserve original sentiment labels separately.
- Generate rating-based sentiment labels.
- Keep machine learning predictions separate.

## 4. Future load phase (pending approval)

- Create PostgreSQL database reviewnexus_db.
- Implement normalized relational tables.
- Define primary and foreign keys.
- Apply appropriate database constraints.
- Load validated records in batches.
- Verify inserted row counts.
- Create analytical indexes and SQL views.

## 5. Data Quality

- Validate input and output schemas.
- Reconcile extracted and transformed records.
- Record accepted and rejected records.
- Generate ETL execution reports.
- Prevent silent data loss.

## 6. Data Governance

- Preserve source dataset integrity.
- Do not fabricate missing values.
- Do not publish third-party raw datasets.
- Maintain pending licensing restrictions.
- Restrict raw review sharing with external AI.

## 7. Planned Deliverables

- Reusable extraction service
- Reusable transformation service
- Database loading service
- Category normalization engine
- Brand normalization engine
- Data validation engine
- ETL execution logs
- Rejected record reports
- Processed datasets
- Automated ETL tests

## 8. Reproduce the Day 5 outputs

Run in PowerShell at the repository root with the existing .venv, the three
configured local source CSVs, Flipkart sidecar, integration report, source
manifest and both existing quarantine files. The verification path deliberately
fails on missing or changed quarantine files. Do not regenerate a baseline
to bypass a mismatch. Keep the restricted inputs and reports local.

```powershell
New-Item -ItemType Directory -Force reports/etl/.pytest_cache/v/cache
.\.venv\Scripts\python.exe scripts/run_final_etl.py
.\.venv\Scripts\python.exe -m pytest -q -o cache_dir=reports/etl/.pytest_cache --junitxml=reports/etl/final/tests.xml
.\.venv\Scripts\python.exe scripts/verify_final_etl.py
.\.venv\Scripts\python.exe scripts/audit_pages.py
.\.venv\Scripts\python.exe scripts/audit_navigation.py
.\.venv\Scripts\python.exe scripts/audit_filters.py
.\.venv\Scripts\python.exe scripts/audit_session.py
.\.venv\Scripts\python.exe scripts/audit_analytics.py
.\.venv\Scripts\python.exe -m compileall -q app.py config.py database.py components pages services scripts tests
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m streamlit run app.py --server.headless=true --server.port=8501
```

Check each exit status before continuing. The final build calls extraction,
missing-value handling, duplicate investigation, text cleaning, type checks,
category and brand normalization, then quality control once. Only accepted
rows receive rating proxies. Run scripts/run_sentiment_labeling.py separately
when the private comparison against the original Flipkart sidecar needs refreshing.
It runs the central pipeline again. Agreement between sources is separate from
evaluation of future ML predictions.

Review reports/etl/final/ for the proposed staging_schema.json, compatibility
checks, product conflicts, dataset_manifest.json, reconciliation.json and
final_etl_summary.json and PNG. The SQL proposal is offline only.
Completeness measures non-null cells across all 24 columns, including fields
unavailable on Flipkart. Conflicts count multiple known brand or category
values within a platform and product ID. Price precision reflects the validated
in-memory value, with no additional rounding at export.

CSV uses UTF-8 with BOM, CRLF records and the reserved missing marker `\N`.
Read with services.etl.final_datasets.load_export and the corresponding
manifest types. Preserve row order. Each temporary CSV must match the
in-memory frame exactly before publication. Replacement is atomic per file.
If interrupted between replacements, treat the set as unverified until the
checksums and verification command pass. Rebuild from verified inputs when
needed. No PostgreSQL connection is used.

See [data dictionary](data_dictionary.md), [usage policy](data_usage_policy.md)
and [roadmap](roadmap.md). Redistribution and commercial clearance are pending.
