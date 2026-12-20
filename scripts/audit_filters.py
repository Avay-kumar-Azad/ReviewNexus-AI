
"""
ReviewNexus AI
Automated Filter Service Audit
"""

import sys

from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(PROJECT_ROOT)
)


from components.filter_demo_data import (
    generate_filter_demo_data
)

from services.filter_service import (
    apply_filters,
    get_filter_summary
)


def run_audit():

    data = generate_filter_demo_data()

    print("=" * 70)
    print("REVIEWNEXUS AI - FILTER AUDIT")
    print("=" * 70)

    print(f"Demo Dataset Records: {len(data)}")

    passed = 0
    failed = 0

    def check(name, condition):

        nonlocal passed, failed

        if condition:

            passed += 1
            print(f"[PASS] {name}")

        else:

            failed += 1
            print(f"[FAIL] {name}")

    # Test 1: No filters

    result = apply_filters(data, {})

    check(
        "No filters",
        len(result) == len(data)
    )

    # Test 2: Amazon

    result = apply_filters(
        data,
        {"platform": "Amazon"}
    )

    check(
        "Amazon platform filter",
        len(result) > 0
        and result["platform"].eq("Amazon").all()
    )

    # Test 3: Flipkart

    result = apply_filters(
        data,
        {"platform": "Flipkart"}
    )

    check(
        "Flipkart platform filter",
        len(result) > 0
        and result["platform"].eq("Flipkart").all()
    )

    # Test 4: Category

    result = apply_filters(
        data,
        {"category": "Smartphones"}
    )

    check(
        "Category filter",
        len(result) > 0
        and result["category"].eq("Smartphones").all()
    )

    # Test 5: Brand

    result = apply_filters(
        data,
        {"brand": "Samsung"}
    )

    check(
        "Brand filter",
        len(result) > 0
        and result["brand"].eq("Samsung").all()
    )

    # Test 6: Product

    result = apply_filters(
        data,
        {"product_name": "Samsung Galaxy"}
    )

    check(
        "Product filter",
        len(result) > 0
        and result["product_name"]
        .eq("Samsung Galaxy").all()
    )

    # Test 7: Rating

    result = apply_filters(
        data,
        {"rating": 5}
    )

    check(
        "Rating filter",
        len(result) > 0
        and result["rating"].eq(5).all()
    )

    # Test 8: Sentiment

    result = apply_filters(
        data,
        {"sentiment": "Negative"}
    )

    check(
        "Sentiment filter",
        len(result) > 0
        and result["sentiment"].eq("Negative").all()
    )

    # Test 9: Date range

    result = apply_filters(
        data,
        {
            "start_date": "2026-01-01",
            "end_date": "2026-01-31"
        }
    )

    check(
        "Date range filter",
        len(result) > 0
        and result["review_date"].between(
            pd.Timestamp("2026-01-01"),
            pd.Timestamp("2026-01-31")
        ).all()
    )

    # Test 10: Search

    result = apply_filters(
        data,
        {"search": "battery"}
    )

    check(
        "Review keyword search",
        len(result) > 0
        and result["review_text"]
        .str.contains(
            "battery",
            case=False,
            regex=False
        ).all()
    )

    # Test 11: Multiple filters

    result = apply_filters(
        data,
        {
            "platform": "Amazon",
            "category": "Smartphones",
            "sentiment": "Positive"
        }
    )

    check(
        "Combined filters",
        len(result) > 0
        and result["platform"].eq("Amazon").all()
        and result["category"].eq("Smartphones").all()
        and result["sentiment"].eq("Positive").all()
    )

    # Test 12: Empty result

    result = apply_filters(
        data,
        {"search": "XYZ_NON_EXISTING_PRODUCT"}
    )

    check(
        "Empty result handling",
        result.empty
    )

    # Test 13: Invalid date range

    try:

        apply_filters(
            data,
            {
                "start_date": "2026-06-01",
                "end_date": "2026-01-01"
            }
        )

        check("Invalid date validation", False)

    except ValueError:

        check("Invalid date validation", True)

    # Test 14: Filter summary

    result = apply_filters(
        data,
        {"platform": "Amazon"}
    )

    summary = get_filter_summary(
        data,
        result
    )

    check(
        "Filter summary calculation",
        summary["total_records"] == len(data)
        and summary["filtered_records"] == len(result)
        and summary["excluded_records"]
        == len(data) - len(result)
    )

    print("-" * 70)

    print(f"Total Tests : {passed + failed}")
    print(f"Passed Tests: {passed}")
    print(f"Failed Tests: {failed}")

    print("-" * 70)

    if failed == 0:

        print("FINAL RESULT: ALL FILTER TESTS PASSED")

    else:

        print("FINAL RESULT: FILTER AUDIT FAILED")

    print("=" * 70)

    return 0 if failed == 0 else 1


if __name__ == "__main__":

    raise SystemExit(run_audit())
