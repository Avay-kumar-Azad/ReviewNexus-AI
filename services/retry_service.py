
"""
ReviewNexus AI
Centralized Retry Management Service

Day 3 - Step 3.6.6
"""

import time
import math

from dataclasses import dataclass
from functools import wraps

from services.exceptions import ReviewNexusError
from services.logger_service import get_logger


logger = get_logger("RetryService")


# ==========================================
# RETRY CONFIGURATION
# ==========================================

@dataclass(frozen=True)
class RetryConfig:

    max_attempts: int = 3

    initial_delay: float = 1.0

    backoff_multiplier: float = 2.0

    max_delay: float = 10.0

    def __post_init__(self):

        if (
            type(self.max_attempts) is not int
            or self.max_attempts < 1
        ):

            raise ValueError(
                "Maximum attempts must be "
                "a positive integer."
            )

        values = [
            self.initial_delay,
            self.backoff_multiplier,
            self.max_delay
        ]

        if not all(math.isfinite(v) for v in values):

            raise ValueError(
                "Retry configuration must be finite."
            )

        if self.initial_delay < 0:

            raise ValueError(
                "Initial delay cannot be negative."
            )

        if self.backoff_multiplier < 1:

            raise ValueError(
                "Backoff multiplier must be at least 1."
            )

        if self.max_delay < 0:

            raise ValueError(
                "Maximum delay cannot be negative."
            )


# ==========================================
# DEFAULT RETRY CONFIGURATION
# ==========================================

DEFAULT_RETRY_CONFIG = RetryConfig()


# ==========================================
# RETRY ELIGIBILITY
# ==========================================

def is_retryable_error(error):

    return (
        isinstance(error, ReviewNexusError)
        and error.retryable
    )


# ==========================================
# CALCULATE RETRY DELAY
# ==========================================

def calculate_retry_delay(
    attempt,
    config=DEFAULT_RETRY_CONFIG
):

    if type(attempt) is not int or attempt < 1:

        raise ValueError(
            "Attempt number must be at least 1."
        )

    delay = min(
        config.initial_delay,
        config.max_delay
    )

    for _ in range(attempt - 1):

        delay = min(
            delay * config.backoff_multiplier,
            config.max_delay
        )

    return delay


# ==========================================
# EXECUTE OPERATION WITH RETRY
# ==========================================

def execute_with_retry(
    operation,
    config=DEFAULT_RETRY_CONFIG,
    operation_name="Application Operation",
    on_retry=None
):

    if not callable(operation):

        raise TypeError(
            "Operation must be callable."
        )

    for attempt in range(
        1,
        config.max_attempts + 1
    ):

        logger.info(
            "%s | Attempt %s/%s",
            operation_name,
            attempt,
            config.max_attempts
        )

        try:

            result = operation()

        except Exception as error:

            error_type = type(error).__name__

            error_code = (
                error.error_code
                if isinstance(error, ReviewNexusError)
                else "RN-999"
            )

            logger.warning(
                "%s | Attempt %s failed | %s | %s",
                operation_name,
                attempt,
                error_type,
                error_code
            )

            # Stop non-retryable errors immediately.

            if not is_retryable_error(error):

                logger.error(
                    "%s | Non-retryable failure",
                    operation_name
                )

                raise

            # Stop when maximum attempts are reached.

            if attempt >= config.max_attempts:

                logger.error(
                    "%s | Maximum attempts reached",
                    operation_name
                )

                raise

            delay = calculate_retry_delay(
                attempt,
                config
            )

            logger.info(
                "%s | Retrying in %.2f seconds",
                operation_name,
                delay
            )

            if on_retry is not None:

                on_retry(
                    attempt,
                    config.max_attempts,
                    delay
                )

            time.sleep(delay)

        else:

            logger.info(
                "%s | Successfully completed "
                "on attempt %s",
                operation_name,
                attempt
            )

            return result


# ==========================================
# REUSABLE RETRY DECORATOR
# ==========================================

def retry_operation(
    config=DEFAULT_RETRY_CONFIG,
    operation_name=None
):

    def decorator(function):

        @wraps(function)
        def wrapper(*args, **kwargs):

            return execute_with_retry(

                operation=lambda: function(
                    *args,
                    **kwargs
                ),

                config=config,

                operation_name=(
                    operation_name
                    or function.__name__
                )
            )

        return wrapper

    return decorator
