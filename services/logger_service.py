
"""
ReviewNexus AI
Centralized Application Logging Service

Day 3 - Step 3.6.1
"""

import logging

from pathlib import Path
from logging.handlers import RotatingFileHandler


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

LOG_DIRECTORY = PROJECT_ROOT / "logs"

LOG_FILE = LOG_DIRECTORY / "reviewnexus.log"

LOGGER_NAME = "ReviewNexusAI"


# ==========================================
# LOGGING CONFIGURATION
# ==========================================

def configure_logger():

    logger = logging.getLogger(LOGGER_NAME)

    logger.setLevel(logging.DEBUG)

    logger.propagate = False

    # Prevent duplicate logging handlers
    # during Streamlit reruns.

    if logger.handlers:

        return logger

    formatter = logging.Formatter(
        fmt=(
            "%(asctime)s | "
            "%(levelname)-8s | "
            "%(name)s | "
            "%(message)s"
        ),
        datefmt="%Y-%m-%d %H:%M:%S"
    )


    # ======================================
    # CONSOLE LOGGING
    # ======================================

    console_handler = logging.StreamHandler()

    console_handler.setLevel(logging.INFO)

    console_handler.setFormatter(formatter)

    logger.addHandler(console_handler)


    # ======================================
    # FILE LOGGING
    # ======================================

    try:

        LOG_DIRECTORY.mkdir(
            parents=True,
            exist_ok=True
        )

        file_handler = RotatingFileHandler(
            filename=LOG_FILE,
            maxBytes=5 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8"
        )

        file_handler.setLevel(logging.DEBUG)

        file_handler.setFormatter(formatter)

        logger.addHandler(file_handler)

    except OSError:

        logger.warning(
            "File logging unavailable. "
            "Console logging remains active."
        )

    return logger


# ==========================================
# GET MODULE LOGGER
# ==========================================

def get_logger(module_name=None):

    logger = configure_logger()

    if module_name:

        return logger.getChild(module_name)

    return logger


# ==========================================
# REUSABLE LOGGING FUNCTIONS
# ==========================================

def log_debug(message, module="Application"):

    get_logger(module).debug(message)


def log_info(message, module="Application"):

    get_logger(module).info(message)


def log_warning(message, module="Application"):

    get_logger(module).warning(message)


def log_error(message, module="Application"):

    get_logger(module).error(message)


def log_critical(message, module="Application"):

    get_logger(module).critical(message)


def log_exception(message, module="Application"):

    get_logger(module).exception(message)


# ==========================================
# LOGGING INFORMATION
# ==========================================

def get_log_file():

    return LOG_FILE


def get_log_directory():

    return LOG_DIRECTORY
