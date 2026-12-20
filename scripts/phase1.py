"""Explicit offline and local publication phases. No automatic retraining on reruns."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("task",choices=["views","core","train","predict","complaints","report"])
    parser.add_argument("--apply",action="store_true")
    args = parser.parse_args()
    if args.task == "views":
        from services.phase1.analytics import install_views
        if not args.apply:
            parser.error("View installation requires --apply")
        install_views()
    if args.task == "core":
        from services.phase1.analytics import execute
        print(execute(True))
    if args.task == "train":
        from services.phase1.training import train
        train()
    if args.task in ("predict","complaints"):
        from services.phase1 import training, complaints
        from scripts.verify_database import verify
        if not verify(mode="populated")["passed"]:
            raise ValueError("Schema validation failed")
        (training if args.task == "predict" else complaints).publish(args.apply)
    if args.task == "report":
        from services.phase1.analytics import execute
        from services.phase1.charts import render
        print(execute())
        render()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("Phase failed:",type(error).__name__,getattr(error,"sqlstate",None))
        sys.exit(1)
