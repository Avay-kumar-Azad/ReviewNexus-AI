
"""
ReviewNexus AI
Navigation Architecture Audit

Day 3 - Step 3.3
"""

import sys

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(PROJECT_ROOT)
)


from components.navigation import (
    NAVIGATION_CONFIG,
    get_all_pages,
    validate_navigation
)


def run_audit():

    print("=" * 75)

    print("REVIEWNEXUS AI - NAVIGATION AUDIT")

    print("=" * 75)

    print(
        f"Navigation Groups: {len(NAVIGATION_CONFIG)}"
    )

    print(
        f"Registered Pages: {len(get_all_pages())}"
    )

    page_number = 0

    for section, pages in NAVIGATION_CONFIG.items():

        print("-" * 75)

        print(
            f"{section.upper()} ({len(pages)} pages)"
        )

        for page in pages:

            page_number += 1

            url = "/" + page["url"]

            print(
                f"{page_number:02d}. "
                f"{page['title']:<27} "
                f"{url}"
            )

    errors = validate_navigation()

    print("-" * 75)

    print("AUDIT SUMMARY")

    print("-" * 75)

    print(
        f"Total Groups : {len(NAVIGATION_CONFIG)}"
    )

    print(
        f"Total Pages  : {len(get_all_pages())}"
    )

    print(
        f"Total Errors : {len(errors)}"
    )

    if errors:

        for error in errors:

            print(f"[ERROR] {error}")

        print("FINAL RESULT: NAVIGATION AUDIT FAILED")

        return 1

    print("FINAL RESULT: NAVIGATION AUDIT PASSED")

    print("=" * 75)

    return 0


if __name__ == "__main__":

    raise SystemExit(run_audit())
