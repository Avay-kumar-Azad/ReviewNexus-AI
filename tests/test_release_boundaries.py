"""Check the release tree without starting research integrations."""

import ast
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def test_demo_import_boundary():
    for filename in ("app.py", "demo_dashboard.py", "synthetic_demo.py"):
        module = ast.parse((ROOT / filename).read_text(encoding="utf-8"))
        for node in ast.walk(module):
            if isinstance(node, ast.Import):
                assert {alias.name for alias in node.names} <= {"pandas", "streamlit", "sqlite3"}
            if isinstance(node, ast.ImportFrom):
                assert node.module in {"contextlib", "synthetic_demo"}


def test_documentation_links():
    for folder in (ROOT / "documentation", ROOT / "powerbi"):
        assert folder.is_dir()
    files = [ROOT / "README.md", *(ROOT / "documentation").rglob("*.md"),
             *(ROOT / "powerbi").rglob("*.md")]
    for file in files:
        for link in re.findall(r"\]\(([^)]+)\)", file.read_text(encoding="utf-8")):
            if link.startswith(("https://", "http://", "#")):
                continue
            target = (file.parent / link.split("#", 1)[0]).resolve()
            assert target.is_relative_to(ROOT) and target.exists(), (file, link)


def test_no_evaluation_rows():
    for folder in ("navigation", "power_query"):
        query = (ROOT / "powerbi" / folder / "Evaluation.m").read_text(encoding="utf-8")
        assert query.strip().endswith(", {})")
