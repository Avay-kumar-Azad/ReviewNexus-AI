
"""
ReviewNexus AI
Centralized Dashboard Service

Day 3 - Step 3.6.7
"""

from services.logger_service import get_logger

from services.validation_service import (
    validate_dataset
)

from services.retry_service import (
    execute_with_retry
)

from services.exceptions import (
    ValidationError
)

from services.filter_service import (
    apply_filters,
    get_filter_summary
)


logger = get_logger("DashboardService")


# ==========================================
# LOAD AND VALIDATE DASHBOARD DATA
# ==========================================

def load_dashboard_data(
    data_loader,
    dashboard_name="Dashboard"
):

    logger.info(
        "%s | Loading dataset",
        dashboard_name
    )

    data = execute_with_retry(

        operation=data_loader,

        operation_name=(
            f"{dashboard_name} Data Loading"
        )
    )

    report = validate_dataset(data)

    if not report["is_valid"]:

        logger.warning(
            "%s | Dataset validation failed",
            dashboard_name
        )

        raise ValidationError(
            "Dashboard dataset failed validation. "
            "Please review the data quality."
        )

    logger.info(
        "%s | Records: %s | Quality: %.2f%%",
        dashboard_name,
        report["total_records"],
        report["quality_score"]
    )

    return data, report


# ==========================================
# FILTER DASHBOARD DATA
# ==========================================

def filter_dashboard_data(
    data,
    filters,
    dashboard_name="Dashboard"
):

    try:

        filtered_data = apply_filters(
            data,
            filters
        )

    except ValueError:

        raise ValidationError(
            "Unable to apply the selected filters. "
            "Please verify your selections."
        ) from None

    summary = get_filter_summary(
        data,
        filtered_data
    )

    logger.info(
        "%s | Total records: %s | Filtered: %s",
        dashboard_name,
        summary["total_records"],
        summary["filtered_records"]
    )

    return filtered_data, summary
