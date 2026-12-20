"""Run the ETL pipeline and publish aggregate reports only."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.etl.etl_config import get_etl_path
from services.etl.pipeline_service import run_etl_pipeline
from services.exceptions import ReviewNexusError
from services.logger_service import get_logger


def main():
    try:
        result = run_etl_pipeline()
        summary = json.dumps(result["summary"], indent=2, allow_nan=False)
        output = get_etl_path("reports") / "pipeline"
        output.mkdir(parents=True, exist_ok=True)
        qc = result["audits"]["quality_control"]
        for key in ("platform_summary", "warning_summary", "rejection_summary"):
            qc[key].to_csv(output / f"{key}.csv", index=False, encoding="utf-8-sig")
        (output / "pipeline_summary.json").write_text(summary, encoding="utf-8")
        print(summary)
    except (ReviewNexusError, OSError, ValueError, TypeError) as exc:
        get_logger("ETL.Runner").error("Execution failed (%s).", type(exc).__name__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
