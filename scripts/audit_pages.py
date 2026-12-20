
"""
ReviewNexus AI
Website Page Architecture Audit

Day 3 - Step 3.1
"""

import ast

from pathlib import Path
from collections import Counter


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

PAGES_DIR = PROJECT_ROOT / "pages"


EXPECTED_PAGES = {
    "home.py": "Home",
    "about.py": "About",
    "dashboard.py": "Executive Dashboard",
    "amazon.py": "Amazon Analytics",
    "flipkart.py": "Flipkart Analytics",
    "comparison.py": "Product Comparison",
    "sentiment.py": "Sentiment Intelligence",
    "complaints.py": "Complaint Intelligence",
    "ml_performance.py": "ML Performance",
    "ai_insights.py": "GenAI Insights Studio",
    "chatbot.py": "AI Review Assistant",
    "upload.py": "Upload Dataset",
    "reports.py": "Reports & Downloads",
    "login.py": "Login",
    "register.py": "Registration",
    "profile.py": "Profile & Settings"
}


# ==========================================
# DUPLICATE WIDGET KEY CHECK
# ==========================================

def find_duplicate_keys(tree):
    """Find repeated literal key arguments."""

    widget_keys = []

    for node in ast.walk(tree):

        if isinstance(node, ast.Call):

            for keyword in node.keywords:

                if keyword.arg == "key":

                    if isinstance(
                        keyword.value,
                        ast.Constant
                    ):

                        if isinstance(
                            keyword.value.value,
                            str
                        ):

                            widget_keys.append(
                                keyword.value.value
                            )

    key_counts = Counter(widget_keys)

    return [
        key
        for key, count in key_counts.items()
        if count > 1
    ]


# ==========================================
# SINGLE PAGE AUDIT
# ==========================================

def audit_page(filename, page_name):
    """Check one website page."""

    file_path = PAGES_DIR / filename

    result = {
        "page": page_name,
        "filename": filename,
        "exists": False,
        "syntax_valid": False,
        "lines": 0,
        "duplicate_keys": [],
        "status": "FAIL",
        "message": ""
    }

    if not file_path.is_file():

        result["message"] = "File missing"

        return result

    result["exists"] = True

    try:

        source_code = file_path.read_text(
            encoding="utf-8-sig"
        )

        result["lines"] = len(
            source_code.splitlines()
        )

        if not source_code.strip():

            result["message"] = "Empty file"

            return result

        tree = ast.parse(
            source_code,
            filename=str(file_path)
        )

        result["syntax_valid"] = True

        result["duplicate_keys"] = (
            find_duplicate_keys(tree)
        )

        if result["duplicate_keys"]:

            result["status"] = "WARNING"

            result["message"] = (
                "Repeated literal keys found"
            )

        else:

            result["status"] = "PASS"

            result["message"] = (
                "Static checks passed"
            )

    except SyntaxError as error:

        result["message"] = (
            f"Syntax error at line {error.lineno}: "
            f"{error.msg}"
        )

    except Exception as error:

        result["message"] = str(error)

    return result


# ==========================================
# COMPLETE APPLICATION AUDIT
# ==========================================

def run_audit():
    """Audit all expected website pages."""

    print("=" * 80)

    print("REVIEWNEXUS AI - WEBSITE PAGE AUDIT")

    print("=" * 80)

    print(f"Project Root: {PROJECT_ROOT}")

    print(f"Pages Folder: {PAGES_DIR}")

    print(f"Expected Pages: {len(EXPECTED_PAGES)}")

    print("-" * 80)

    results = []

    for filename, page_name in EXPECTED_PAGES.items():

        result = audit_page(
            filename,
            page_name
        )

        results.append(result)

    print(
        f"{'NO.':<5}"
        f"{'PAGE':<29}"
        f"{'LINES':<10}"
        f"{'STATUS':<10}"
    )

    print("-" * 80)

    for index, result in enumerate(
        results,
        start=1
    ):

        print(
            f"{index:<5}"
            f"{result['page']:<29}"
            f"{result['lines']:<10}"
            f"{result['status']:<10}"
        )

        if result["status"] != "PASS":

            print(
                f"     Details: {result['message']}"
            )

        if result["duplicate_keys"]:

            print(
                "     Repeated keys: "
                + ", ".join(
                    result["duplicate_keys"]
                )
            )

    # ======================================
    # UNEXPECTED PAGE FILES
    # ======================================

    actual_files = {
        file.name
        for file in PAGES_DIR.glob("*.py")
        if file.is_file()
    }

    unexpected_files = (
        actual_files - set(EXPECTED_PAGES)
    )

    # ======================================
    # AUDIT SUMMARY
    # ======================================

    passed = sum(
        result["status"] == "PASS"
        for result in results
    )

    warnings = sum(
        result["status"] == "WARNING"
        for result in results
    )

    failed = sum(
        result["status"] == "FAIL"
        for result in results
    )

    existing = sum(
        result["exists"]
        for result in results
    )

    total_lines = sum(
        result["lines"]
        for result in results
    )

    print("-" * 80)

    print("AUDIT SUMMARY")

    print("-" * 80)

    print(f"Expected Pages  : {len(EXPECTED_PAGES)}")

    print(f"Existing Pages  : {existing}")

    print(f"Passed Pages    : {passed}")

    print(f"Warning Pages   : {warnings}")

    print(f"Failed Pages    : {failed}")

    print(f"Total Code Lines: {total_lines}")

    print(
        f"Unexpected Files: {len(unexpected_files)}"
    )

    if unexpected_files:

        for filename in sorted(unexpected_files):

            print(f"  - {filename}")

    print("=" * 80)

    if failed:

        print("FINAL RESULT: AUDIT FAILED")

    elif warnings or unexpected_files:

        print("FINAL RESULT: REVIEW REQUIRED")

    else:

        print("FINAL RESULT: ALL STATIC CHECKS PASSED")

    print("=" * 80)

    return 1 if failed else 0


# ==========================================
# SCRIPT ENTRY POINT
# ==========================================

if __name__ == "__main__":

    raise SystemExit(run_audit())
