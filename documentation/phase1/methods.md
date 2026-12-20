# Phase 1 methods and reproduction

> **Research reference only.** These procedures describe the separate research environment. Private inputs, live services and historical validation outputs are absent. Use the [standalone demo](../../README.md) in this release. Do not run setup, loading, account or publishing workflows against an existing installation.

## Database publication

The [Day 6 mapping](../database/dictionary.md) remains authoritative.
Use the combined CSV only for building observations. The loader validates
the manifest encoding, null marker, SHA-256 and types, both platform exports,
all original IDs, the protected source and quarantine hashes and the Day 5
reconciliation totals. It rejects invalid staging values. The rating proxy and
its origin remain on reviews. The original Flipkart labels stay in the sidecar.

The local loader requires the verified PostgreSQL database and reference
taxonomy. Database settings come from the existing local configuration.
A dry run opens a read-only repeatable-read snapshot. The apply path repeats
validation and holds a transaction-scoped advisory lock shared by the phase
writers. Each table is checked on its natural key and full tuple. Any
unexpected key, conflicting values or duplicate stored identity stops the run.
The dry run uses temporary negative numbers in Python only to resolve missing
brand lookups. PostgreSQL assigns all real brand identities.

Brands use exact non-null spellings. Customers use only known platform-scoped
identities. Products use platform and source product ID. Keep different
platforms separate even if names match. Product metadata must agree across
observations. The source ASIN and price remain on reviews. Null means unknown.
There is no replacement with zero, false, inferred dates or synthetic IDs.

Psycopg COPY streams typed rows in batches of at most 1,000 using quoted,
allowlisted relation and column names. Other values use bound parameters.
One transaction covers the four base destinations. Validation compares each
dimension and every reconstructed review tuple before commit. An exception
rolls back that transaction. Separate guarded transactions cover views,
predictions and complaint links. A later failure does not undo an earlier
verified stage. The final checks use a separate connection to verify all 11
relationships and the six destinations. Do not run competing importers.
The predictions and complaint publishers expect a single Phase 1 version.
Stop for a migration review before introducing additional versions or edits.

## Reproduction on this machine

Run from the project root in PowerShell with the existing .venv. The load,
view creation, training and publication steps have already run. They are
listed for reproducibility, not as startup tasks. Avoid regenerating datasets.
The model trainer refuses to replace an existing artifact. Keep the trusted
local view receipt and model metadata. A missing receipt on an existing view
requires inspection. Never remove an existing object to force a retry.

```powershell
.\.venv\Scripts\python.exe scripts/run_phase1_load.py
.\.venv\Scripts\python.exe scripts/run_phase1_load.py --apply
.\.venv\Scripts\python.exe scripts/phase1.py views --apply
.\.venv\Scripts\python.exe scripts/phase1.py core
.\.venv\Scripts\python.exe scripts/phase1.py train
.\.venv\Scripts\python.exe scripts/phase1.py predict --apply
.\.venv\Scripts\python.exe scripts/phase1.py complaints --apply
.\.venv\Scripts\python.exe scripts/phase1.py report
```

The first command does not write database rows. The apply commands for rows
include their own dry runs. The core command produces preliminary business
results. Use report after all associations and predictions are present to
refresh all 55 CSVs and charts. Run only the following for repeat verification.

```powershell
.\.venv\Scripts\python.exe scripts/verify_database.py --populated
.\.venv\Scripts\python.exe scripts/verify_phase1.py
$env:REVIEWNEXUS_LIVE_TESTS = '1'
.\.venv\Scripts\python.exe -m pytest -q -o cache_dir=reports/etl/.pytest_cache --junitxml=reports/phase1/tests.xml
.\.venv\Scripts\python.exe -m pip check
Remove-Item Env:REVIEWNEXUS_LIVE_TESTS
```

The default verifier still enforces the historical seed-only Day 6 state.
With the new data use --populated. Script 07 also remains a historical
empty-table check. Never reset the database to satisfy it.

## Analytical methodology

The application continues to use demo data. For future integration use
`services.phase1.analytics.metric("Q08")` for a platform DataFrame. Use
catalogue() for the complete approved list. Do not accept SQL from a user.
The two security-invoker views enforce caller permissions. rn_sample has one
row per review and counts its issue links. rn_complaints has one row per link.
Neither returns review text or customer IDs. Grant no access to private
review IDs from an external BI tool. A separate aggregate reporting role
and permission review remain necessary.

The unit is an accepted review. The mean is review-weighted and satisfaction
is the percentage of accepted ratings at least four. Negative means one or
two and neutral means three. Missing brands and optional source fields stay
unknown. Product rankings require at least 20 reviews and brand rankings 50.
A mean does not establish product quality. Dates are available only on Amazon.
Observed months can have gaps. Moving means weight the last three observed
months equally, with shorter initial windows. No cross-platform price comparison
is appropriate. Currency, product comparability and representativeness remain
unverified. See the [SQL analytics source](../../sql/analytics/) for query definitions.

## NLP, evaluation and deployment boundaries

The only ML feature source is review_text. NFKC normalization, Unicode case
folding and whitespace normalization happen on a copy. Tokens keep contractions,
punctuation, emoji and non-Latin text. The small English stop list preserves
negation. Character-level splitting of combining marks and limited multilingual
coverage can reduce quality. The rating itself, product IDs, titles, labels and
metadata never enter the feature matrix. Explicit star mentions in natural
text can still correlate with the target.

Group identical normalized lexical token sets, then connect pairs at Jaccard
similarity of at least 0.80 and use transitive components. A rare-first prefix
and length filter prune candidates before exact intersection checks. Punctuation
is retained for classification but generally ignored for grouping. This blocks
overlap by this definition, including reordered copies. It cannot rule out
paraphrases, semantic similarity, shared customers or shared products.

StratifiedGroupKFold with five folds, shuffling and seed 42 assigns the first
fold to final testing, second to validation and other three to training.
Fit a separate word unigram/bigram TF-IDF vectorizer per classifier on training
only (minimum document count 2, sublinear TF, maximum 45,000 features).
Logistic regression and linear SVM use balanced class weights. Multinomial
Naive Bayes uses balanced sample weights and alpha 0.3. Select maximum
validation macro F1 with worst-class F1 as tie-breaker. Keep the original
training fit. Test only the selected classifier and a training-majority
constant baseline on the held-out fold. Proxy agreement is not accuracy
against independent human annotations.

For local inference use `services.phase1.nlp.predict(texts)` with nonempty
strings. The trusted local joblib file is checked against its JSON digest.
Never load untrusted serialized models. The digest detects changes but does
not establish provenance. Version rn1 uses a SHA-256 prefix. No model or rule
confidence was stored. The full set of predictions includes training rows.
Use split.csv locally to separate partitions. Q55 is operational agreement
across all reviews, never an independent performance estimate.

## Complaint audit

context-v1 pairs a topic with a nearby problem cue within a clause, generally
allowing up to three intervening tokens. Self-contained phrases can trigger
an issue directly. Local negation, resolved-issue and contrast handling reduce
false matches. Each review can contribute at most one link per category.
No rating or predicted label triggers a complaint. The review-level rate counts
one or more hits divided by all accepted reviews in scope. Pareto shares use
all issue associations as the denominator.

The automated audit sampled 40 items in each platform × rating proxy × detection
stratum with seed 42. The 480 sampled reviews were stable to added outer spaces.
A second seeded sample used up to 30 positive detections per topic, 297 total
associations. All retained the topic after uppercasing. The samples are
balanced stress checks, not prevalence estimates. The audit exports only
aggregate counts of evidence types, negation markers and proxy disagreements.
For example, 26 of 30 sampled delivery-delay detections had positive proxies.
Prioritize those cases for local manual review. Synthetic tests exercise
negation, multiple topics and non-complaints. Real precision and recall are
unknown without independent human labels. Sarcasm, multilingual phrases,
unrelated nearby words and long-range negation remain risks.

## Governance

Restricted to local academic analysis pending licensing clearance. Keep
.env, exports, review IDs, model artifacts, vocabularies, diagnostics, raw
query results, test XML and private reports out of Git. Never send raw
feedback to external AI. Use prepared views only with reviewed permissions.
There were no grants, table changes, replacement writes or external AI calls.
