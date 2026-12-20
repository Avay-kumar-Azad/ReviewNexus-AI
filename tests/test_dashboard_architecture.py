
"""
ReviewNexus AI
Dashboard Architecture Automated Tests

Day 3 - Step 3.7.6
"""

import ast

from pathlib import Path

import pandas as pd
import pytest

from components.dashboard_config import (
    get_dashboard_config,
    get_all_dashboards,
    get_dashboard_count,
    get_ai_enabled_dashboards,
    get_platform_dashboards,
    get_total_kpi_count,
    get_total_chart_count,
    validate_dashboard_config,
    PLATFORM_COLORS
)

from components.dashboard_layout import (
    render_platform_dashboard,
    render_dashboard_header,
    render_dashboard_quality,
    render_platform_kpis,
    render_platform_charts,
    render_dashboard_records,
    render_dashboard_ai_preview
)

from components.filter_demo_data import (
    generate_filter_demo_data
)

from services.analytics_service import (
    calculate_business_metrics,
    calculate_percentage,
    get_sentiment_distribution,
    get_rating_distribution,
    get_platform_performance,
    get_category_performance,
    get_brand_performance,
    get_monthly_trends,
    get_top_rated_products
)

from services.dashboard_service import (
    load_dashboard_data,
    filter_dashboard_data
)

from services.exceptions import ValidationError


PROJECT_ROOT = Path(
    __file__
).resolve().parents[1]


# ==========================================
# TEST DATA FIXTURE
# ==========================================

@pytest.fixture
def demo_data():

    return generate_filter_demo_data(
        total_reviews=1000,
        seed=42
    )


# ==========================================
# SECTION 1: DASHBOARD CONFIGURATION
# 8 TEST CASES
# ==========================================

def test_dashboard_count():

    assert get_dashboard_count() == 7


def test_dashboard_configuration_validity():

    assert validate_dashboard_config() == []


def test_dashboard_files_exist():

    for config in get_all_dashboards().values():

        file_path = (
            PROJECT_ROOT / config["file"]
        )

        assert file_path.is_file()


def test_ai_enabled_dashboards():

    assert len(
        get_ai_enabled_dashboards()
    ) == 7


def test_platform_dashboards():

    assert set(
        get_platform_dashboards()
    ) == {"amazon", "flipkart"}


def test_configured_kpi_count():

    assert get_total_kpi_count() == 42


def test_configured_chart_count():

    assert get_total_chart_count() == 44


def test_configuration_isolation():

    config = get_dashboard_config(
        "amazon"
    )

    config["title"] = "Modified Title"

    original = get_dashboard_config(
        "amazon"
    )

    assert original["title"] == (
        "Amazon Analytics"
    )


# ==========================================
# SECTION 2: DASHBOARD LAYOUT ARCHITECTURE
# 5 TEST CASES
# ==========================================

def test_dashboard_layout_callable():

    assert callable(
        render_platform_dashboard
    )


def test_reusable_layout_components():

    components = [

        render_dashboard_header,

        render_dashboard_quality,

        render_platform_kpis,

        render_platform_charts,

        render_dashboard_records,

        render_dashboard_ai_preview

    ]

    assert all(
        callable(component)
        for component in components
    )


def test_flipkart_page_integration():

    file_path = (
        PROJECT_ROOT
        / "pages"
        / "flipkart.py"
    )

    source = file_path.read_text(
        encoding="utf-8-sig"
    )

    tree = ast.parse(source)

    calls = [

        node

        for node in ast.walk(tree)

        if isinstance(node, ast.Call)

        and isinstance(node.func, ast.Name)

        and node.func.id
        == "render_platform_dashboard"

    ]

    assert len(calls) == 1

    assert len(calls[0].args) == 1

    argument = calls[0].args[0]

    assert isinstance(
        argument,
        ast.Constant
    )

    assert argument.value == "flipkart"


def test_platform_brand_colors():

    assert PLATFORM_COLORS["Amazon"] == (
        "#FF9900"
    )

    assert PLATFORM_COLORS["Flipkart"] == (
        "#2874F0"
    )


def test_dashboard_python_syntax():

    for config in get_all_dashboards().values():

        file_path = (
            PROJECT_ROOT / config["file"]
        )

        source = file_path.read_text(
            encoding="utf-8-sig"
        )

        ast.parse(source)


# ==========================================
# SECTION 3: ANALYTICAL METRICS
# 8 TEST CASES
# ==========================================

def test_total_business_reviews(demo_data):

    metrics = calculate_business_metrics(
        demo_data
    )

    assert metrics["total_reviews"] == 1000


def test_sentiment_reconciliation(demo_data):

    metrics = calculate_business_metrics(
        demo_data
    )

    total = (

        metrics["positive_reviews"]

        + metrics["negative_reviews"]

        + metrics["neutral_reviews"]

    )

    assert total == 1000


def test_sentiment_distribution(demo_data):

    result = get_sentiment_distribution(
        demo_data
    )

    assert len(result) == 3

    assert result["Reviews"].sum() == 1000


def test_rating_distribution(demo_data):

    result = get_rating_distribution(
        demo_data
    )

    assert len(result) == 5

    assert result["Reviews"].sum() == 1000


def test_category_performance(demo_data):

    result = get_category_performance(
        demo_data
    )

    assert result["total_reviews"].sum() == 1000


def test_brand_performance(demo_data):

    result = get_brand_performance(
        demo_data
    )

    assert result["total_reviews"].sum() == 1000


def test_monthly_trends(demo_data):

    result = get_monthly_trends(
        demo_data
    )

    assert len(result) == 6

    assert result["total_reviews"].sum() == 1000


def test_top_rated_products(demo_data):

    result = get_top_rated_products(
        demo_data,
        limit=5,
        minimum_reviews=5
    )

    assert len(result) == 5

    assert result[
        "total_reviews"
    ].ge(5).all()

    assert result[
        "average_rating"
    ].is_monotonic_decreasing


# ==========================================
# SECTION 4: PLATFORM DATA CONSISTENCY
# 5 TEST CASES
# ==========================================

def test_amazon_review_count(demo_data):

    amazon = demo_data[
        demo_data["platform"] == "Amazon"
    ]

    assert len(amazon) == 615


def test_flipkart_review_count(demo_data):

    flipkart = demo_data[
        demo_data["platform"] == "Flipkart"
    ]

    assert len(flipkart) == 385


def test_platform_reconciliation(demo_data):

    result = get_platform_performance(
        demo_data
    )

    assert len(result) == 2

    assert result["total_reviews"].sum() == 1000


def test_shared_dashboard_data_quality(demo_data):

    data, report = load_dashboard_data(

        data_loader=lambda: demo_data,

        dashboard_name="Architecture Test"

    )

    assert len(data) == 1000

    assert report["is_valid"] is True

    assert report["quality_score"] == 100


def test_flipkart_filter_isolation(demo_data):

    filtered, summary = filter_dashboard_data(

        data=demo_data,

        filters={"platform": "Flipkart"},

        dashboard_name="Flipkart Test"

    )

    assert len(filtered) == 385

    assert filtered["platform"].eq(
        "Flipkart"
    ).all()

    assert summary["filtered_records"] == 385

    assert summary["matched_percentage"] == 38.5


# ==========================================
# SECTION 5: ERROR AND EDGE-CASE HANDLING
# 4 TEST CASES
# ==========================================

def test_unknown_dashboard():

    with pytest.raises(KeyError):

        get_dashboard_config(
            "unknown_dashboard"
        )


def test_empty_analytical_metrics(demo_data):

    result = calculate_business_metrics(
        demo_data.head(0)
    )

    assert result["total_reviews"] == 0

    assert result["average_rating"] == 0

    assert result["positive_percentage"] == 0

    assert calculate_percentage(0, 0) == 0


def test_missing_analytical_columns(demo_data):

    invalid_data = demo_data.drop(
        columns=["sentiment"]
    )

    with pytest.raises(ValidationError):

        calculate_business_metrics(
            invalid_data
        )


def test_analytics_does_not_modify_source(demo_data):

    original = demo_data.copy(
        deep=True
    )

    calculate_business_metrics(
        demo_data
    )

    get_monthly_trends(
        demo_data
    )

    get_platform_performance(
        demo_data
    )

    pd.testing.assert_frame_equal(
        demo_data,
        original
    )
