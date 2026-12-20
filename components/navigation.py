
"""
ReviewNexus AI
Centralized Navigation Architecture

Day 3 - Step 3.3
"""

from pathlib import Path
from collections import Counter

import streamlit as st

from components.page_registry import PAGE_REGISTRY


# ==========================================
# PROJECT ROOT
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]


# ==========================================
# CENTRALIZED NAVIGATION CONFIGURATION
# ==========================================

NAVIGATION_CONFIG = {

    "Workspace": [

        {
            "key": "home",
            "file": "pages/home.py",
            "title": "Home",
            "icon": ":material/home:",
            "url": "",
            "default": True
        },

        {
            "key": "about",
            "file": "pages/about.py",
            "title": "About",
            "icon": ":material/info:",
            "url": "about"
        }

    ],

    "Analytical Intelligence": [

        {
            "key": "dashboard",
            "file": "pages/dashboard.py",
            "title": "Executive Dashboard",
            "icon": ":material/dashboard:",
            "url": "executive-dashboard"
        },

        {
            "key": "amazon",
            "file": "pages/amazon.py",
            "title": "Amazon Analytics",
            "icon": ":material/shopping_cart:",
            "url": "amazon-analytics"
        },

        {
            "key": "flipkart",
            "file": "pages/flipkart.py",
            "title": "Flipkart Analytics",
            "icon": ":material/shopping_bag:",
            "url": "flipkart-analytics"
        },

        {
            "key": "comparison",
            "file": "pages/comparison.py",
            "title": "Product Comparison",
            "icon": ":material/compare_arrows:",
            "url": "product-comparison"
        },

        {
            "key": "sentiment",
            "file": "pages/sentiment.py",
            "title": "Sentiment Intelligence",
            "icon": ":material/psychology:",
            "url": "sentiment-intelligence"
        },

        {
            "key": "complaints",
            "file": "pages/complaints.py",
            "title": "Complaint Intelligence",
            "icon": ":material/warning:",
            "url": "complaint-intelligence"
        },

        {
            "key": "ml_performance",
            "file": "pages/ml_performance.py",
            "title": "ML Performance",
            "icon": ":material/monitoring:",
            "url": "ml-performance"
        }

    ],

    "Generative AI": [

        {
            "key": "ai_insights",
            "file": "pages/ai_insights.py",
            "title": "GenAI Insights Studio",
            "icon": ":material/auto_awesome:",
            "url": "genai-insights"
        },

        {
            "key": "chatbot",
            "file": "pages/chatbot.py",
            "title": "AI Review Assistant",
            "icon": ":material/smart_toy:",
            "url": "ai-review-assistant"
        }

    ],

    "Data Management": [

        {
            "key": "upload",
            "file": "pages/upload.py",
            "title": "Upload Dataset",
            "icon": ":material/upload_file:",
            "url": "upload-dataset"
        },

        {
            "key": "reports",
            "file": "pages/reports.py",
            "title": "Reports & Downloads",
            "icon": ":material/download:",
            "url": "reports-downloads"
        }

    ],

    "Account Management": [

        {
            "key": "login",
            "file": "pages/login.py",
            "title": "Login",
            "icon": ":material/login:",
            "url": "login"
        },

        {
            "key": "register",
            "file": "pages/register.py",
            "title": "Registration",
            "icon": ":material/person_add:",
            "url": "registration"
        },

        {
            "key": "profile",
            "file": "pages/profile.py",
            "title": "Profile & Settings",
            "icon": ":material/settings:",
            "url": "profile-settings"
        }

    ]

}


# ==========================================
# GET ALL REGISTERED PAGES
# ==========================================

def get_all_pages():
    """Return a flat list of navigation pages."""

    return [
        page
        for pages in NAVIGATION_CONFIG.values()
        for page in pages
    ]


# ==========================================
# GET PAGE BY KEY
# ==========================================

def get_page_config(page_key):
    """Return configuration for a specific page."""

    for page in get_all_pages():

        if page["key"] == page_key:

            return page

    raise KeyError(
        f"Unknown navigation page: {page_key}"
    )


# ==========================================
# FIND DUPLICATE VALUES
# ==========================================

def find_duplicates(values):
    """Return repeated values."""

    return [
        value
        for value, count in Counter(values).items()
        if count > 1
    ]


# ==========================================
# VALIDATE NAVIGATION CONFIGURATION
# ==========================================

def validate_navigation():
    """Validate files, routes and page metadata."""

    errors = []

    pages = get_all_pages()

    if len(pages) != 16:

        errors.append(
            f"Expected 16 pages, found {len(pages)}"
        )

    keys = [
        page["key"]
        for page in pages
    ]

    urls = [
        page["url"]
        for page in pages
    ]

    files = [
        page["file"]
        for page in pages
    ]

    titles = [
        page["title"]
        for page in pages
    ]

    for field, values in [
        ("page keys", keys),
        ("URL paths", urls),
        ("page files", files),
        ("page titles", titles)
    ]:

        duplicates = find_duplicates(values)

        if duplicates:

            errors.append(
                f"Duplicate {field}: {duplicates}"
            )

    default_pages = [
        page
        for page in pages
        if page.get("default", False)
    ]

    if len(default_pages) != 1:

        errors.append(
            "Exactly one default page is required."
        )

    elif (
        default_pages[0]["key"] != "home"
        or default_pages[0]["url"] != ""
    ):

        errors.append(
            "Home must be the default root page."
        )

    for section, section_pages in NAVIGATION_CONFIG.items():

        for page in section_pages:

            file_path = PROJECT_ROOT / page["file"]

            if not file_path.is_file():

                errors.append(
                    f"Missing page file: {page['file']}"
                )

            if page["key"] in ("home", "dashboard"):

                continue

            metadata = PAGE_REGISTRY.get(page["key"])

            if metadata is None:

                errors.append(
                    f"Missing page metadata: {page['key']}"
                )

                continue

            if metadata["section"] != section:

                errors.append(
                    f"Section mismatch: {page['key']}"
                )

            if (
                page["key"] != "about"
                and metadata["title"] != page["title"]
            ):

                errors.append(
                    f"Title mismatch: {page['key']}"
                )

    expected_metadata_keys = set(keys) - {
        "home",
        "dashboard"
    }

    if set(PAGE_REGISTRY) != expected_metadata_keys:

        errors.append(
            "Navigation and page registry keys differ."
        )

    return errors


# ==========================================
# BUILD STREAMLIT NAVIGATION
# ==========================================

def build_navigation():
    """Build grouped Streamlit navigation."""

    errors = validate_navigation()

    if errors:

        st.error(
            "Navigation configuration error."
        )

        for error in errors:

            st.write(f"- {error}")

        st.stop()

    navigation_groups = {}

    for section, pages in NAVIGATION_CONFIG.items():

        navigation_groups[section] = [

            st.Page(
                page["file"],
                title=page["title"],
                icon=page["icon"],
                url_path=page["url"],
                default=page.get("default", False)
            )

            for page in pages

        ]

    selected = st.navigation(navigation_groups, position="hidden")
    with st.sidebar:
        for section, pages in navigation_groups.items():
            with st.expander(section, expanded=any(p.title == selected.title for p in pages)):
                for page in pages:
                    st.page_link(page)
    return selected
