# ReviewNexus AI | Local website guide

> **Research reference only.** These procedures describe the separate research environment. Private inputs, live services and historical validation outputs are absent. Use the [standalone demo](../README.md) in this release. Do not run setup, loading, account or publishing workflows against an existing installation.

## Run and navigate

From the repository root in PowerShell, use the existing populated database, trusted local Phase 1 model and reports. Keep the project .env private. Install requirements into the project environment if needed.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open http://localhost:8501. Expand a sidebar group to navigate. Home links to the executive dashboard, registration and login. About describes the academic project and data limitations. Guest access allows sample analysis. Registration activates a local viewer account without email verification. Sign in to save briefs and see the latest 50 saved items and activities. Sign out before sharing the computer. Profile changes to password invalidate previous sessions on the next interaction.

## Reading the dashboards

Executive, Amazon, Flipkart, product comparison, sentiment and complaints share a filter form. Search for a title or product code, choose from up to 100 matches, then apply. To compare across searches, apply the first selection before adding the second. Use All platforms for cross-platform comparisons. Products are marketplace-specific. There is no inferred product equivalence or price comparison. Platform pages enforce their marketplace. Filters persist within the session until reset. Review search is a literal substring match in PostgreSQL. Dates exclude unknowns, including Flipkart. Minimum volume applies per platform product after all other filters. Brand and product tables show up to 100 by volume.

Ratings four and five define satisfaction. Positive, neutral and negative counts are rating proxies. Original Flipkart sentiment remains separate. Stored predictions include training records. Use ML Performance for grouped held-out evaluation. Logistic regression maximized validation macro F1, which weights each class equally. The majority baseline and winner use the same test split. Complaint rate counts distinct flagged reviews. Associations overlap, including when filtering to reviews mentioning one issue. Detection is heuristic. Use the local predictor on Sentiment for a single text.

## Architecture and UI

The app entrypoint initializes session state and native navigation. Thin route modules delegate to components/workspace.py. The Python services in services/phase2 separate metrics, accounts, Gemini and files. SQLAlchemy read transactions aggregate rn_sample and rn_complaints, selecting the latest stored prediction for the verified model version. Public all-sample and platform-only results are cached for 90 seconds. A single filtered session snapshot expires after 90 seconds on the next interaction. Refresh invalidates that snapshot. Shared dimension choices expire after five minutes. No private user results are globally cached. The local classifier is loaded once after checksum verification. Trust only local training artifacts.

Native containers, three-column KPI rows, two-column charts and grouped expanders target a laptop viewport. Streamlit controls typography, spacing, theme switching and breakpoint behavior. Use Settings for the overall theme. Profile controls session preferences for chart appearance, reports and default platform. The existing schema has no dedicated preference columns.

## Gemini and assistant

The Google Gen AI SDK reads GEMINI_API_KEY locally. With GEMINI_MODEL empty it discovers available Flash models and prefers Flash Lite. Generation and regeneration require a click. The assistant routes supported phrases to fixed topics locally. Check the displayed evidence scope before generating. Free text, group names, searches, customer information and uploaded files stay local. The service sends anonymous numeric groups, with a minimum of ten reviews or associations for sample groups. Model evaluation uses aggregate scores. This threshold is a disclosure precaution and provides no formal differential privacy guarantee.

Structured output requires valid evidence references. Numerical prose and links are restricted. Read the evidence table for exact values. AI interpretation can be wrong. Requests time out, retry transient server errors within a bound and report access or quota failures. Generated results remain in session until replaced or cleared. Download JSON or explicitly save a signed-in result. Saved data includes local scope and evidence, with search text redacted. Chat messages are session-only. Never enter secrets. A key or provider failure leaves the underlying evidence usable.

## Files and security

Uploads accept local UTF-8 CSV or first-sheet XLSX, up to 2 MB, 2,000 records and 40 fields. Use plain values without external links or formulas. Select different text and rating columns. Inspect duplicate candidates, missing values, text validity and ratings separately. Row numbers align local downloads to the upload. No canonical records change.

Reports offers local CSV sections, Excel sheets and PDF summaries. Inspect filters and definitions before interpreting results. No standard export includes customer identifiers or review bodies. Treat reports, browser captures, model artifacts and screenshots as private. Licensing restrictions remain in force. Commercial use and redistribution require separate clearance.

Passwords use Argon2id. Login throttling is in-process, per normalized address, with a five-minute window. Streamlit server-side identity expires after 30 minutes of inactivity on the next rerun. Account state and version are checked on reruns. Ownership is enforced in parameterized queries. Identity changes clear session state. Only users, ai_insights and analysis_history have application writes. SECRET_KEY is reserved. There is no custom token scheme. Local authentication lacks verified email, recovery, MFA, distributed throttling and production hardening.

The configured PostgreSQL role has superuser, database creation and role creation privileges. Application checks cannot contain a compromised role. Before any wider use provision a separate least-privilege role under separate authorization. No privileges or schema changes are included here. Keep the server on loopback.

## Troubleshooting and regression

Check PostgreSQL availability and the configured database if a dashboard fails. Restore the verified Phase 1 report and matching trusted model if model validation fails. For Gemini errors check model access, quota and connectivity without logging the key. Do not reload reviews or retrain as a troubleshooting shortcut.

```powershell
$env:REVIEWNEXUS_LIVE_TESTS="1"
.\.venv\Scripts\python.exe -m pytest -q -o cache_dir=reports/etl/.pytest_cache
.\.venv\Scripts\python.exe -m pip check
```

Live tests use local reads. Account writes and provider calls are simulated in regression tests. Keep live Gemini smoke checks separate. Power BI remains a subsequent phase.
