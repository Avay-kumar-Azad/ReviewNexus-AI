
"""
ReviewNexus AI
Automated Application Service Tests

Day 3 - Step 3.6.8
"""

import pytest
import pandas as pd

from components.filter_demo_data import (
    generate_filter_demo_data
)

from services.exceptions import (
    DatabaseError,
    DatasetError,
    ValidationError,
    EmptyDataError,
    GeminiAIError,
    get_error_information
)

from services.validation_service import (
    validate_dataset,
    require_valid_dataset
)

from services.retry_service import (
    RetryConfig,
    execute_with_retry,
    calculate_retry_delay,
    is_retryable_error,
    retry_operation
)

from services.dashboard_service import (
    load_dashboard_data,
    filter_dashboard_data
)

from services.logger_service import (
    get_logger
)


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
# SECTION 1: EXCEPTION TESTING
# ==========================================

def test_database_error():

    error = DatabaseError()

    assert error.error_code == "RN-101"
    assert error.retryable is True


def test_validation_error():

    error = ValidationError()

    assert error.error_code == "RN-202"
    assert error.retryable is False


def test_gemini_error():

    error = GeminiAIError()

    assert error.error_code == "RN-401"
    assert error.retryable is True


def test_custom_error_information():

    result = get_error_information(
        DatabaseError()
    )

    assert result["error_code"] == "RN-101"
    assert result["retryable"] is True


def test_unexpected_error_privacy():

    result = get_error_information(
        RuntimeError("PRIVATE_INTERNAL_MESSAGE")
    )

    assert result["error_code"] == "RN-999"

    assert (
        "PRIVATE_INTERNAL_MESSAGE"
        not in result["message"]
    )


# ==========================================
# SECTION 2: DATASET VALIDATION TESTING
# ==========================================

def test_clean_dataset(demo_data):

    report = validate_dataset(demo_data)

    assert report["is_valid"] is True
    assert report["total_records"] == 1000
    assert report["quality_score"] == 100


def test_missing_required_column(demo_data):

    data = demo_data.drop(
        columns=["review_text"]
    )

    report = validate_dataset(data)

    assert report["is_valid"] is False

    assert (
        "review_text"
        in report["missing_columns"]
    )


def test_missing_values(demo_data):

    data = demo_data.copy()

    data.loc[0, "brand"] = None

    report = validate_dataset(data)

    assert report["is_valid"] is False
    assert report["missing_values"]["brand"] == 1


def test_duplicate_records(demo_data):

    data = pd.concat(
        [demo_data, demo_data.head(10)],
        ignore_index=True
    )

    report = validate_dataset(data)

    assert report["is_valid"] is False
    assert report["duplicate_records"] == 10


def test_duplicate_review_ids(demo_data):

    data = demo_data.copy()

    data.loc[1, "review_id"] = data.loc[
        0, "review_id"
    ]

    data.loc[1, "platform"] = data.loc[
        0, "platform"
    ]

    report = validate_dataset(data)

    assert report["is_valid"] is False
    assert report["duplicate_review_ids"] == 1


def test_invalid_rating(demo_data):

    data = demo_data.copy()

    data.loc[0, "rating"] = 7

    report = validate_dataset(data)

    assert report["is_valid"] is False
    assert report["invalid_ratings"] == 1


def test_invalid_platform(demo_data):

    data = demo_data.copy()

    data.loc[0, "platform"] = "Unknown"

    report = validate_dataset(data)

    assert report["is_valid"] is False
    assert report["invalid_platforms"] == 1


def test_invalid_review_date(demo_data):

    data = demo_data.copy()

    data["review_date"] = (
        data["review_date"].astype(str)
    )

    data.loc[0, "review_date"] = "invalid-date"

    report = validate_dataset(data)

    assert report["is_valid"] is False
    assert report["invalid_dates"] == 1


def test_empty_review_text(demo_data):

    data = demo_data.copy()

    data.loc[0, "review_text"] = ""

    report = validate_dataset(data)

    assert report["is_valid"] is False
    assert report["empty_reviews"] == 1


def test_empty_dataset(demo_data):

    with pytest.raises(EmptyDataError):

        validate_dataset(
            demo_data.head(0)
        )


def test_invalid_dataframe():

    with pytest.raises(DatasetError):

        validate_dataset(
            "Invalid dataset"
        )


def test_require_valid_dataset(demo_data):

    data = demo_data.copy()

    data.loc[0, "rating"] = 10

    with pytest.raises(ValidationError):

        require_valid_dataset(data)


# ==========================================
# SECTION 3: RETRY FUNCTIONALITY TESTING
# ==========================================

def test_retry_configuration():

    config = RetryConfig()

    assert config.max_attempts == 3
    assert config.initial_delay == 1.0


def test_invalid_retry_configuration():

    with pytest.raises(ValueError):

        RetryConfig(max_attempts=0)


def test_retry_delay():

    config = RetryConfig()

    delays = [
        calculate_retry_delay(i, config)
        for i in range(1, 7)
    ]

    assert delays == [1, 2, 4, 8, 10, 10]


def test_retry_eligibility():

    assert is_retryable_error(
        DatabaseError()
    ) is True

    assert is_retryable_error(
        GeminiAIError()
    ) is True

    assert is_retryable_error(
        ValidationError()
    ) is False


def test_immediate_success():

    result = execute_with_retry(
        operation=lambda: "Success"
    )

    assert result == "Success"


def test_retry_after_failure():

    attempts = {"count": 0}

    def operation():

        attempts["count"] += 1

        if attempts["count"] == 1:

            raise DatabaseError()

        return "Recovered"

    result = execute_with_retry(
        operation=operation,
        config=RetryConfig(
            max_attempts=3,
            initial_delay=0
        )
    )

    assert result == "Recovered"
    assert attempts["count"] == 2


def test_maximum_retry_attempts():

    attempts = {"count": 0}

    def operation():

        attempts["count"] += 1

        raise DatabaseError()

    with pytest.raises(DatabaseError):

        execute_with_retry(
            operation=operation,
            config=RetryConfig(
                max_attempts=3,
                initial_delay=0
            )
        )

    assert attempts["count"] == 3


def test_non_retryable_error():

    attempts = {"count": 0}

    def operation():

        attempts["count"] += 1

        raise ValidationError()

    with pytest.raises(ValidationError):

        execute_with_retry(
            operation=operation,
            config=RetryConfig(
                max_attempts=3,
                initial_delay=0
            )
        )

    assert attempts["count"] == 1


def test_retry_decorator():

    @retry_operation(
        config=RetryConfig(
            initial_delay=0
        )
    )
    def operation():

        return "Decorator Working"

    assert operation() == "Decorator Working"


# ==========================================
# SECTION 4: DASHBOARD SERVICE TESTING
# ==========================================

def test_dashboard_data_loading(demo_data):

    data, report = load_dashboard_data(
        data_loader=lambda: demo_data,
        dashboard_name="Test Dashboard"
    )

    assert len(data) == 1000
    assert report["is_valid"] is True


def test_dashboard_invalid_dataset(demo_data):

    data = demo_data.copy()

    data.loc[0, "rating"] = 9

    with pytest.raises(ValidationError):

        load_dashboard_data(
            data_loader=lambda: data,
            dashboard_name="Test Dashboard"
        )


def test_dashboard_platform_filter(demo_data):

    filtered, summary = filter_dashboard_data(
        data=demo_data,
        filters={"platform": "Amazon"},
        dashboard_name="Test Dashboard"
    )

    assert len(filtered) == 615

    assert filtered["platform"].eq(
        "Amazon"
    ).all()

    assert summary["filtered_records"] == 615


def test_dashboard_category_filter(demo_data):

    filtered, summary = filter_dashboard_data(
        data=demo_data,
        filters={
            "platform": "Amazon",
            "category": "Smartphones"
        },
        dashboard_name="Test Dashboard"
    )

    assert len(filtered) == 114
    assert summary["filtered_records"] == 114


def test_dashboard_empty_results(demo_data):

    filtered, summary = filter_dashboard_data(
        data=demo_data,
        filters={
            "search": "XYZ123ABC"
        },
        dashboard_name="Test Dashboard"
    )

    assert filtered.empty
    assert summary["filtered_records"] == 0


def test_dashboard_filter_summary(demo_data):

    filtered, summary = filter_dashboard_data(
        data=demo_data,
        filters={},
        dashboard_name="Test Dashboard"
    )

    assert len(filtered) == 1000
    assert summary["total_records"] == 1000
    assert summary["matched_percentage"] == 100


# ==========================================
# SECTION 5: LOGGING SERVICE TESTING
# ==========================================

def test_logger_creation():

    logger = get_logger("AutomatedTest")

    assert logger.name == (
        "ReviewNexusAI.AutomatedTest"
    )


def test_logger_consistency():

    logger1 = get_logger("AutomatedTest")
    logger2 = get_logger("AutomatedTest")

    assert logger1 is logger2
