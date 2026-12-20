# Source edition roadmap

The supported release path is the [synthetic demonstration](../README.md). The research components are included for source review. Their data, operational settings, model, approved narrative snapshots and populated reports are excluded.

1. Keep the local demo reproducible with deterministic fixtures and no external services.
2. If a separate study is authorized, establish rights to its inputs and define a new manifest before attempting ETL.
3. Validate the [database design](database/dictionary.md) in a separate test environment with least-privilege roles.
4. Reproduce the [ML methodology](phase1/methods.md) on approved data and evaluate a newly trained model.
5. Reconcile each [BI template](../powerbi/documentation/guide.md) and test slicers, reset and cross-filtering on a separate copy.
6. Review privacy, capacity, secrets and hosting requirements before any deployment.
