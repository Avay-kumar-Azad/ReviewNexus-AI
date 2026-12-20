
"""
ReviewNexus AI
Analytical Metrics Audit

Day 3 - Step 3.7.3
"""

import sys

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(PROJECT_ROOT)
)

from components.filter_demo_data import (
    generate_filter_demo_data
)

from services.analytics_service import (
    calculate_percentage,
    calculate_average,
    calculate_business_metrics,
    get_sentiment_distribution,
    get_rating_distribution,
    get_platform_performance,
    get_category_performance,
    get_brand_performance,
    get_product_performance,
    get_monthly_trends,
    get_top_rated_products,
    generate_analytics_summary
)


print("=" * 70)

print(
    "REVIEWNEXUS AI - ANALYTICAL METRICS AUDIT"
)

print("=" * 70)


data = generate_filter_demo_data(
    total_reviews=1000,
    seed=42
)

amazon_data = data[
    data["platform"] == "Amazon"
].copy()

flipkart_data = data[
    data["platform"] == "Flipkart"
].copy()


metrics = calculate_business_metrics(data)

amazon_metrics = calculate_business_metrics(
    amazon_data
)

flipkart_metrics = calculate_business_metrics(
    flipkart_data
)

sentiment = get_sentiment_distribution(data)

ratings = get_rating_distribution(data)

platforms = get_platform_performance(data)

categories = get_category_performance(data)

brands = get_brand_performance(data)

products = get_product_performance(data)

monthly = get_monthly_trends(data)

top_products = get_top_rated_products(
    data,
    limit=5
)

empty_metrics = calculate_business_metrics(
    data.head(0)
)

summary = generate_analytics_summary(data)


tests = [

    (
        "Total review count",
        metrics["total_reviews"] == 1000
    ),

    (
        "Amazon review count",
        amazon_metrics["total_reviews"] == 615
    ),

    (
        "Flipkart review count",
        flipkart_metrics["total_reviews"] == 385
    ),

    (
        "Amazon average rating",
        amazon_metrics["average_rating"] == 4.00
    ),

    (
        "Average rating range",
        1 <= metrics["average_rating"] <= 5
    ),

    (
        "Unique product count",
        metrics["total_products"] == 15
    ),

    (
        "Sentiment count reconciliation",
        (
            metrics["positive_reviews"]
            + metrics["negative_reviews"]
            + metrics["neutral_reviews"]
        ) == 1000
    ),

    (
        "Sentiment distribution",
        sentiment["Reviews"].sum() == 1000
    ),

    (
        "Rating distribution",
        ratings["Reviews"].sum() == 1000
    ),

    (
        "Five rating categories",
        len(ratings) == 5
    ),

    (
        "Platform performance",
        platforms["total_reviews"].sum() == 1000
    ),

    (
        "Category performance",
        categories["total_reviews"].sum() == 1000
    ),

    (
        "Brand performance",
        brands["total_reviews"].sum() == 1000
    ),

    (
        "Product performance",
        products["total_reviews"].sum() == 1000
    ),

    (
        "Monthly trend reconciliation",
        monthly["total_reviews"].sum() == 1000
    ),

    (
        "Six months of review data",
        len(monthly) == 6
    ),

    (
        "Top product limit",
        len(top_products) == 5
    ),

    (
        "Minimum product review count",
        top_products["total_reviews"].ge(5).all()
    ),

    (
        "Zero division handling",
        calculate_percentage(0, 0) == 0
    ),

    (
        "Empty average handling",
        calculate_average([]) == 0
    ),

    (
        "Empty dataset metrics",
        empty_metrics["total_reviews"] == 0
    ),

    (
        "Customer satisfaction calculation",
        metrics["customer_satisfaction"]
        == calculate_percentage(
            data["rating"].ge(4).sum(),
            len(data)
        )
    ),

    (
        "Complete analytical summary",
        len(summary) == 9
    )
]


passed = 0
failed = 0


for name, result in tests:

    if result:

        print(f"[PASS] {name}")

        passed += 1

    else:

        print(f"[FAIL] {name}")

        failed += 1


print("-" * 70)

print(f"Total Tests : {len(tests)}")

print(f"Passed Tests: {passed}")

print(f"Failed Tests: {failed}")

print("-" * 70)


if failed == 0:

    print(
        "FINAL RESULT: ALL ANALYTICAL TESTS PASSED"
    )

else:

    print(
        "FINAL RESULT: ANALYTICAL TESTS FAILED"
    )


print("=" * 70)

sys.exit(0 if failed == 0 else 1)
