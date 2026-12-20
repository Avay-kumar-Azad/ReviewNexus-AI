
from pathlib import Path

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Branding directory
BRANDING_DIR = BASE_DIR / "assets" / "branding"

# Application information
APP_NAME = "ReviewNexus AI"

APP_SUBTITLE = (
    "E-Commerce Review Intelligence "
    "& Generative AI Insights"
)

APP_TAGLINE = "Turn Reviews Into Intelligence."

APP_VERSION = "0.1.0"

# Logo paths
LOGO_ICON = BRANDING_DIR / "logo_icon.png"
LOGO_LIGHT = BRANDING_DIR / "logo_light.png"
LOGO_DARK = BRANDING_DIR / "logo_dark.png"

# Professional brand colors
COLORS = {
    "navy": "#0F172A",
    "primary": "#7C3AED",
    "secondary": "#38BDF8",
    "background": "#F1F5F9",
    "card": "#FFFFFF",
    "positive": "#22C55E",
    "negative": "#EF4444",
    "neutral": "#EAB308",
    "amazon": "#FF9900",
    "flipkart": "#2874F0",
    "text_primary": "#0F172A",
    "text_secondary": "#64748B",
    "ai_background": "#EDE9FE"
}


def validate_branding():
    """Check whether all required logos exist."""

    required_files = [
        LOGO_ICON,
        LOGO_LIGHT,
        LOGO_DARK
    ]

    missing_files = [
        file.name
        for file in required_files
        if not file.is_file()
    ]

    if missing_files:
        raise FileNotFoundError(
            "Missing branding files: "
            + ", ".join(missing_files)
        )

    return True


if __name__ == "__main__":
    validate_branding()

    print("Brand configuration verified successfully.")
    print(f"Application: {APP_NAME}")
    print(f"Version: {APP_VERSION}")
    print(f"Branding directory: {BRANDING_DIR}")
