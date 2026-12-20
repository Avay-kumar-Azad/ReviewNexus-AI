"""Default to a read-only validation. --apply runs that validation before loading."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services.phase1.loading import run


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    try:
        result = run(parser.parse_args().apply)
        print(result)
    except Exception as error:
        print("Load stopped:", type(error).__name__, getattr(error, "sqlstate", None))
        if type(error) is ValueError and str(error).startswith(("Unexpected or conflicting", "Schema or")):
            print(str(error))
        sys.exit(1)
