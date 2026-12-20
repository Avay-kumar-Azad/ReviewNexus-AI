# ReviewNexus AI

**Source edition ? Local synthetic demonstration**

Explore how customer satisfaction and reported problems vary across two fictional marketplaces. The dashboard runs locally with generated records. It needs no account, database server, API key, trained model or private dataset.

## Run the demo

Use Python 3.13 in a new environment. From the repository root in Windows PowerShell, run the following commands.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
```

Open [localhost:8501](http://localhost:8501). Choose a marketplace and category. Compare the share of four- and five-star ratings with counts of fictional issues. Reset the filters to return to the combined view. The monthly table shows the figures behind the trend.

## Hosting configuration

Community Cloud should use the root `app.py`, Python 3.13 and `requirements.txt`. The root dependency file contains only the two direct dashboard dependencies. Keep `requirements-demo.txt` identical for existing demo instructions. Research and BI packages are optional development dependencies. The hosted process supplies its own server binding. Always use `--server.address localhost` when testing locally.

The dashboard requires no secrets, external assets or database connection. Its in-memory SQLite database is recreated from deterministic inputs. This is a deployment candidate. No public link has been issued. See [Community Cloud readiness](documentation/community_cloud.md) for measurements, permissions and deployment steps.

## Business objectives

- Compare satisfaction within a clearly defined scope and show the number of observations behind each percentage.
- Help a retail analyst decide which service issues deserve investigation.
- Keep rating proxies, observed labels, rule-based flags and model predictions distinct.
- Make each interpretation traceable to a query or calculation.

## What runs here

```mermaid
flowchart LR
    A[Deterministic Python fixtures] --> B[In-memory SQLite]
    B --> C[Parameterized SQL]
    C --> D[pandas aggregates]
    D --> E[Streamlit and ECharts]
```

Only the synthetic page is registered. Filters run bound SQL against a fresh in-memory fixture. Each synthetic record has at most one issue flag. Mean rating and satisfaction use review counts as weights. No customer text or external inference is involved. The examples illustrate the interface and are unsuitable for marketplace comparisons outside the demo.

## Research architecture

The source includes reference implementations from a larger local study. These components are separate from the runnable demo.

| Component | Design and release boundary |
|---|---|
| Data engineering | Python validation, normalization, provenance and quarantine rules. Independent inputs and a new manifest are required. |
| SQL analytics | PostgreSQL, SQLAlchemy and psycopg support product, platform, satisfaction and complaint analysis. Distinct flagged reviews and overlapping issue counts are separate measures. |
| Machine learning | Grouped train, validation and test splits with TF-IDF, logistic regression, Multinomial Naive Bayes and linear SVM. Validation macro F1 guides model selection. Rating proxies have limited independence as labels. No trained weights or evaluation scores are bundled. |
| Website | The research implementation includes 16 route modules, Plotly analytics, local inference, upload handling, reports and account workflows. These modules are reference code and are not exposed by the demo. |
| Gemini | Research code generates explanations after an explicit request using allowlisted aggregate evidence. No live API calls, chat history or secrets are required by this release. |
| Power BI | Six page designs cover executive metrics, marketplaces, sentiment, products, complaints and AI insights. Evaluation tables are empty, prediction version is unset and narrative rows are absent. No populated Desktop report is included. |

Read the [source roadmap](documentation/roadmap.md), [data policy](documentation/data_usage_policy.md), [database dictionary](documentation/database/dictionary.md), [ML methods](documentation/phase1/methods.md) and [BI guide](powerbi/documentation/guide.md). Research scripts assume separate authorization, data contracts and infrastructure. Do not run them against an existing database.

## Testing

For the wider offline suite, install the development dependencies in the same environment.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-research.txt -r powerbi/requirements.txt
.\.venv\Scripts\python.exe -m pytest -q -o cache_dir=reports/etl/.pytest_cache -rs
```

Use `tests/test_publication.py` for the focused demo checks. The source-only suite exercises all twelve marketplace and category filter combinations, SQL parameter handling, Streamlit reruns and reset, and reference logic. Tests requiring a private generated Desktop project or academic exports are conditional. The Windows research dependency lock is supplied for reference. The demo has its own two direct dependencies.

### Original source release validation

On Windows with Python 3.13.7 and the existing development environment, the independent offline suite completed in **100.55 seconds with 484 passes and 2 skips**. The skipped checks require a generated Desktop project and private academic documents. A separate loopback browser check confirmed both charts, a marketplace filter, reset and mobile-width layout. This was not a fresh dependency install or a live PostgreSQL, Desktop or Gemini test.

The [release inventory](RELEASE_INVENTORY.tsv) lists included, adapted, excluded and newly written files. Some source files differ only in text encoding. The original private history is excluded.

**Original implementation benchmarks.** A single research replay reduced SQL statements from 36 to 18, including transaction setup. Seven output digests matched. Elapsed service time changed from 24.286 seconds to 6.8016 seconds under different CPU loads. This observation does not predict performance of the synthetic demo. The original private environment passed 513 tests in 108.99 seconds. That count applies only to the original installation.

## Responsible use and limitations

The original Amazon and Flipkart inputs have unresolved redistribution terms. This release contains no review datasets, customer identifiers, fitted model, populated PBIX, academic exports or original branding assets. Confirm data rights before any independent study. The synthetic dashboard does not establish real-world accuracy or business outcomes.

The original study left some Desktop interactions and reopened persistence unverified. Live Gemini availability was not retested. Any hosted version requires its own security assessment, least-privilege data access, protected secrets, session and upload controls and resource testing. **No hosted deployment is provided.**
