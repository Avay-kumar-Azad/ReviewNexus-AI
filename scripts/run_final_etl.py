"""Build and verify local Day 5 outputs without touching a database."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.etl.final_datasets import finalize, protected_files
from services.etl.pipeline_service import run_etl_pipeline


def main():
    protected = protected_files()
    result = finalize(run_etl_pipeline(), protected)
    print(result["combined"])
    print(result["compatibility"])


if __name__ == "__main__":
    main()
