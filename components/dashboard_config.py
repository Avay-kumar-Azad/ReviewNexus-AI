
"""
ReviewNexus AI
Centralized Dashboard Configuration

Day 3 - Step 3.7.2
"""

from copy import deepcopy


# ==========================================
# APPLICATION COLOR PALETTE
# ==========================================

DASHBOARD_COLORS = {
    "primary": "#7C3AED",
    "secondary": "#38BDF8",
    "background": "#F1F5F9",
    "sidebar": "#0F172A",
    "card": "#FFFFFF",
    "text_primary": "#0F172A",
    "text_secondary": "#64748B",
    "positive": "#22C55E",
    "negative": "#EF4444",
    "neutral": "#EAB308",
    "amazon": "#FF9900",
    "flipkart": "#2874F0",
    "ai_background": "#EDE9FE"
}


# ==========================================
# SENTIMENT COLORS
# ==========================================

SENTIMENT_COLORS = {
    "Positive": DASHBOARD_COLORS["positive"],
    "Negative": DASHBOARD_COLORS["negative"],
    "Neutral": DASHBOARD_COLORS["neutral"]
}


# ==========================================
# PLATFORM COLORS
# ==========================================

PLATFORM_COLORS = {
    "Amazon": DASHBOARD_COLORS["amazon"],
    "Flipkart": DASHBOARD_COLORS["flipkart"]
}


# ==========================================
# DASHBOARD REGISTRY
# ==========================================

DASHBOARD_CONFIG = {

    "executive": {

        "title": "Executive Dashboard",
        "file": "pages/dashboard.py",
        "icon": "📊",
        "color": "#7C3AED",

        "description": (
            "Monitor overall customer satisfaction, "
            "review trends and business performance."
        ),

        "platform": None,
        "filters_enabled": True,
        "ai_enabled": True,
        "downloads_enabled": True,

        "kpis": [
            "Total Reviews",
            "Average Rating",
            "Customer Satisfaction",
            "Positive Sentiment",
            "Complaint Rate",
            "Total Products"
        ],

        "charts": [
            "Monthly Review Trends",
            "Platform Distribution",
            "Sentiment Distribution",
            "Complaint Distribution",
            "Rating Distribution",
            "Platform Sentiment",
            "Complaint Heatmap",
            "Complaint Pareto"
        ]
    },

    "amazon": {

        "title": "Amazon Analytics",
        "file": "pages/amazon.py",
        "icon": "🛒",
        "color": "#FF9900",

        "description": (
            "Analyze Amazon customer reviews, "
            "product performance and satisfaction."
        ),

        "platform": "Amazon",
        "filters_enabled": True,
        "ai_enabled": True,
        "downloads_enabled": True,

        "kpis": [
            "Total Reviews",
            "Filtered Reviews",
            "Average Rating",
            "Positive Sentiment",
            "Total Products",
            "Total Brands"
        ],

        "charts": [
            "Sentiment Distribution",
            "Rating Distribution",
            "Category Performance",
            "Monthly Review Trends",
            "Brand Performance",
            "Top Rated Products"
        ]
    },

    "flipkart": {

        "title": "Flipkart Analytics",
        "file": "pages/flipkart.py",
        "icon": "🛍️",
        "color": "#2874F0",

        "description": (
            "Analyze Flipkart customer reviews, "
            "product performance and satisfaction."
        ),

        "platform": "Flipkart",
        "filters_enabled": True,
        "ai_enabled": True,
        "downloads_enabled": True,

        "kpis": [
            "Total Reviews",
            "Filtered Reviews",
            "Average Rating",
            "Positive Sentiment",
            "Total Products",
            "Total Brands"
        ],

        "charts": [
            "Sentiment Distribution",
            "Rating Distribution",
            "Category Performance",
            "Monthly Review Trends",
            "Brand Performance",
            "Top Rated Products"
        ]
    },

    "comparison": {

        "title": "Product Comparison",
        "file": "pages/comparison.py",
        "icon": "⚖️",
        "color": "#0891B2",

        "description": (
            "Compare matched products across "
            "Amazon and Flipkart."
        ),

        "platform": None,
        "filters_enabled": True,
        "ai_enabled": True,
        "downloads_enabled": True,

        "kpis": [
            "Matched Products",
            "Amazon Average Rating",
            "Flipkart Average Rating",
            "Rating Difference",
            "Amazon Positive Sentiment",
            "Flipkart Positive Sentiment"
        ],

        "charts": [
            "Platform Rating Comparison",
            "Product Sentiment Comparison",
            "Review Volume Comparison",
            "Complaint Rate Comparison",
            "Category Comparison",
            "Product Performance Ranking"
        ]
    },

    "sentiment": {

        "title": "Sentiment Intelligence",
        "file": "pages/sentiment.py",
        "icon": "😊",
        "color": "#22C55E",

        "description": (
            "Analyze positive, negative and "
            "neutral customer sentiments."
        ),

        "platform": None,
        "filters_enabled": True,
        "ai_enabled": True,
        "downloads_enabled": True,

        "kpis": [
            "Total Analyzed Reviews",
            "Positive Reviews",
            "Negative Reviews",
            "Neutral Reviews",
            "Positive Sentiment Rate",
            "Negative Sentiment Rate"
        ],

        "charts": [
            "Sentiment Distribution",
            "Monthly Sentiment Trends",
            "Platform Sentiment",
            "Category Sentiment",
            "Brand Sentiment",
            "Sentiment Heatmap"
        ]
    },

    "complaints": {

        "title": "Complaint Intelligence",
        "file": "pages/complaints.py",
        "icon": "⚠️",
        "color": "#EF4444",

        "description": (
            "Identify customer complaints, "
            "recurring issues and improvement areas."
        ),

        "platform": None,
        "filters_enabled": True,
        "ai_enabled": True,
        "downloads_enabled": True,

        "kpis": [
            "Total Complaints",
            "Complaint Rate",
            "Most Frequent Complaint",
            "Affected Products",
            "Amazon Complaint Rate",
            "Flipkart Complaint Rate"
        ],

        "charts": [
            "Complaint Categories",
            "Monthly Complaint Trends",
            "Platform Complaints",
            "Product Complaints",
            "Complaint Heatmap",
            "Complaint Pareto"
        ]
    },

    "ml_performance": {

        "title": "ML Performance",
        "file": "pages/ml_performance.py",
        "icon": "🤖",
        "color": "#6366F1",

        "description": (
            "Evaluate sentiment classification "
            "models and compare performance."
        ),

        "platform": None,
        "filters_enabled": False,
        "ai_enabled": True,
        "downloads_enabled": True,

        "kpis": [
            "Models Evaluated",
            "Best Model",
            "Accuracy",
            "Macro Precision",
            "Macro Recall",
            "Macro F1 Score"
        ],

        "charts": [
            "Model Accuracy Comparison",
            "Precision Comparison",
            "Recall Comparison",
            "F1 Score Comparison",
            "Confusion Matrix",
            "Class Performance"
        ]
    }
}


# ==========================================
# GET DASHBOARD CONFIGURATION
# ==========================================

def get_dashboard_config(dashboard_key):

    if dashboard_key not in DASHBOARD_CONFIG:

        raise KeyError(
            f"Unknown dashboard: {dashboard_key}"
        )

    return deepcopy(
        DASHBOARD_CONFIG[dashboard_key]
    )


# ==========================================
# GET ALL DASHBOARDS
# ==========================================

def get_all_dashboards():

    return deepcopy(DASHBOARD_CONFIG)


# ==========================================
# GET DASHBOARD COUNT
# ==========================================

def get_dashboard_count():

    return len(DASHBOARD_CONFIG)


# ==========================================
# GET AI-ENABLED DASHBOARDS
# ==========================================

def get_ai_enabled_dashboards():

    return [
        key
        for key, config in DASHBOARD_CONFIG.items()
        if config["ai_enabled"]
    ]


# ==========================================
# GET PLATFORM DASHBOARDS
# ==========================================

def get_platform_dashboards():

    return [
        key
        for key, config in DASHBOARD_CONFIG.items()
        if config["platform"] is not None
    ]


# ==========================================
# GET DASHBOARD KPI COUNT
# ==========================================

def get_total_kpi_count():

    return sum(
        len(config["kpis"])
        for config in DASHBOARD_CONFIG.values()
    )


# ==========================================
# GET DASHBOARD CHART COUNT
# ==========================================

def get_total_chart_count():

    return sum(
        len(config["charts"])
        for config in DASHBOARD_CONFIG.values()
    )


# ==========================================
# VALIDATE DASHBOARD CONFIGURATION
# ==========================================

def validate_dashboard_config():

    errors = []

    required_fields = [
        "title",
        "file",
        "icon",
        "color",
        "description",
        "platform",
        "filters_enabled",
        "ai_enabled",
        "downloads_enabled",
        "kpis",
        "charts"
    ]

    if len(DASHBOARD_CONFIG) != 7:

        errors.append(
            "Exactly 7 dashboards are required."
        )

    titles = []
    files = []

    for key, config in DASHBOARD_CONFIG.items():

        for field in required_fields:

            if field not in config:

                errors.append(
                    f"{key}: Missing field {field}"
                )

        titles.append(
            config.get("title")
        )

        files.append(
            config.get("file")
        )

        if not config.get("kpis"):

            errors.append(
                f"{key}: No KPIs configured."
            )

        if not config.get("charts"):

            errors.append(
                f"{key}: No charts configured."
            )

        if config.get("platform") not in [
            None, "Amazon", "Flipkart"
        ]:

            errors.append(
                f"{key}: Unsupported platform."
            )

    if len(titles) != len(set(titles)):

        errors.append(
            "Duplicate dashboard titles detected."
        )

    if len(files) != len(set(files)):

        errors.append(
            "Duplicate dashboard files detected."
        )

    return errors
