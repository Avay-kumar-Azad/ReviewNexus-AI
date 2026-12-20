
# ==========================================
# ReviewNexus AI - Project Configuration
# ==========================================

from pathlib import Path

# Project Information
APP_NAME = "ReviewNexus AI"

APP_SUBTITLE = (
    "E-Commerce Review Intelligence "
    "& Generative AI Insights"
)

APP_TAGLINE = "Turn Reviews Into Intelligence."

APP_VERSION = "0.1.0"

# Project Directories
BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

ASSETS_DIR = BASE_DIR / "assets"
MODELS_DIR = BASE_DIR / "models"
REPORTS_DIR = BASE_DIR / "reports"
LOGS_DIR = BASE_DIR / "logs"

# Supported Platforms
SUPPORTED_PLATFORMS = ["Amazon", "Flipkart"]

# Official Brand Colors
COLORS = {
    "primary": "#7C3AED",
    "secondary": "#38BDF8",
    "sidebar": "#0F172A",
    "background": "#F1F5F9",
    "card": "#FFFFFF",
    "text_primary": "#0F172A",
    "text_secondary": "#64748B",
    "positive": "#22C55E",
    "negative": "#EF4444",
    "neutral": "#EAB308",
    "amazon": "#FF9900",
    "flipkart": "#2874F0",
    "ai_background": "#EDE9FE",
}

# Sentiment Colors
SENTIMENT_COLORS = {
    "Positive": COLORS["positive"],
    "Negative": COLORS["negative"],
    "Neutral": COLORS["neutral"],
}

# Platform Colors
PLATFORM_COLORS = {
    "Amazon": COLORS["amazon"],
    "Flipkart": COLORS["flipkart"],
}

# Power BI Canvas
POWER_BI_WIDTH = 1280
POWER_BI_HEIGHT = 720

# Application Settings
DEFAULT_PORT = 8501
MAX_UPLOAD_SIZE_MB = 200

# PostgreSQL settings are read lazily so the demo can run without a database.
DATABASE_NAME = "reviewnexus_db"


def database_settings():
    """Return validated local settings without mutating the process environment."""
    import os
    from dotenv import dotenv_values
    from services.exceptions import ConfigurationError

    file_values = dotenv_values(BASE_DIR / ".env", interpolate=False)
    keys = ("HOST", "PORT", "NAME", "USER", "PASSWORD")
    values = {k: os.environ.get("DB_" + k, file_values.get("DB_" + k)) for k in keys}
    if any(not v or not v.strip() or "\x00" in v for v in values.values()):
        raise ConfigurationError("Missing or invalid database configuration.")
    port = values["PORT"]
    if (not port.isascii() or not port.isdigit() or len(port) > 5
            or not 1 <= int(port) <= 65535
            or values["HOST"] not in ("localhost", "127.0.0.1", "::1")
            or values["NAME"] != DATABASE_NAME):
        raise ConfigurationError("Invalid local database target.")
    return dict(host=values["HOST"], port=int(port), database=DATABASE_NAME,
                username=values["USER"], password=values["PASSWORD"])
