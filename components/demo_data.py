
import pandas as pd


def get_platform_data():

    return pd.DataFrame({
        "Platform": ["Amazon", "Flipkart"],
        "Reviews": [30000, 20000]
    })


def get_monthly_data():

    return pd.DataFrame({
        "Month": [
            "Jan", "Feb", "Mar",
            "Apr", "May", "Jun"
        ],
        "Reviews": [
            5500, 6500, 7000,
            8500, 10000, 12500
        ]
    })


def get_sentiment_data():

    return pd.DataFrame({
        "Sentiment": [
            "Positive",
            "Negative",
            "Neutral"
        ],
        "Reviews": [
            38400,
            7600,
            4000
        ]
    })


def get_complaint_data():

    return pd.DataFrame({
        "Complaint": [
            "Product Quality",
            "Battery",
            "Delivery",
            "Packaging",
            "Pricing"
        ],
        "Count": [
            1800,
            1400,
            1200,
            1000,
            800
        ]
    })


def get_platform_sentiment_data():

    return pd.DataFrame({
        "Platform": [
            "Amazon",
            "Amazon",
            "Amazon",
            "Flipkart",
            "Flipkart",
            "Flipkart"
        ],
        "Sentiment": [
            "Positive",
            "Negative",
            "Neutral",
            "Positive",
            "Negative",
            "Neutral"
        ],
        "Reviews": [
            23400,
            4200,
            2400,
            15000,
            3400,
            1600
        ]
    })


def get_rating_data():

    return pd.DataFrame({
        "Rating": [1, 2, 3, 4, 5],
        "Reviews": [
            2000,
            2500,
            3200,
            18100,
            24200
        ]
    })


def get_heatmap_data():

    return pd.DataFrame(
        {
            "Quality": [600, 500, 400, 300],
            "Battery": [700, 300, 250, 150],
            "Delivery": [400, 300, 300, 200],
            "Packaging": [300, 250, 250, 200],
            "Pricing": [250, 200, 200, 150]
        },
        index=[
            "Smartphones",
            "Laptops",
            "Headphones",
            "Smartwatches"
        ]
    )
