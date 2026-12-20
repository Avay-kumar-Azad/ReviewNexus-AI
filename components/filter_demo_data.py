
"""
ReviewNexus AI
Synthetic Review Dataset for Filter Testing
"""

import pandas as pd
import numpy as np


def generate_filter_demo_data(
    total_reviews=1000,
    seed=42
):

    rng = np.random.default_rng(seed)

    products = [
        ("Smartphones", "Samsung", "Samsung Galaxy"),
        ("Smartphones", "Apple", "Apple iPhone"),
        ("Smartphones", "OnePlus", "OnePlus Nord"),
        ("Laptops", "HP", "HP Pavilion"),
        ("Laptops", "Dell", "Dell Inspiron"),
        ("Laptops", "Lenovo", "Lenovo IdeaPad"),
        ("Headphones", "Sony", "Sony Headphones"),
        ("Headphones", "boAt", "boAt Rockerz"),
        ("Smartwatches", "Noise", "Noise ColorFit"),
        ("Smartwatches", "Samsung", "Galaxy Watch"),
        ("Smart TVs", "LG", "LG Smart TV"),
        ("Smart TVs", "Sony", "Sony Bravia"),
        ("Speakers", "JBL", "JBL Speaker"),
        ("Speakers", "boAt", "boAt Stone"),
        (
            "Electronic Accessories",
            "Logitech",
            "Logitech Mouse"
        )
    ]

    positive_reviews = [
        "Excellent product and good quality.",
        "Very satisfied with the performance.",
        "Good value for money.",
        "Fast delivery and excellent packaging."
    ]

    neutral_reviews = [
        "Average product performance.",
        "Product is acceptable for the price.",
        "Some features could be improved."
    ]

    negative_reviews = [
        "Poor product quality.",
        "Battery performance is disappointing.",
        "Delivery was delayed.",
        "Product packaging was damaged."
    ]

    records = []

    for review_id in range(1, total_reviews + 1):

        category, brand, product = products[
            int(rng.integers(0, len(products)))
        ]

        platform = rng.choice(
            ["Amazon", "Flipkart"],
            p=[0.60, 0.40]
        )

        rating = int(
            rng.choice(
                [1, 2, 3, 4, 5],
                p=[0.08, 0.07, 0.10, 0.30, 0.45]
            )
        )

        if rating >= 4:

            sentiment = "Positive"

            review_text = rng.choice(
                positive_reviews
            )

        elif rating == 3:

            sentiment = "Neutral"

            review_text = rng.choice(
                neutral_reviews
            )

        else:

            sentiment = "Negative"

            review_text = rng.choice(
                negative_reviews
            )

        review_date = (
            pd.Timestamp("2026-01-01")
            + pd.Timedelta(
                days=int(rng.integers(0, 181))
            )
        )

        records.append({
            "review_id": f"DEMO{review_id:06d}",
            "platform": str(platform),
            "category": category,
            "brand": brand,
            "product_name": product,
            "review_date": review_date,
            "rating": rating,
            "sentiment": sentiment,
            "review_text": str(review_text)
        })

    return pd.DataFrame(
        records,
        columns=[
            "review_id",
            "platform",
            "category",
            "brand",
            "product_name",
            "review_date",
            "rating",
            "sentiment",
            "review_text"
        ]
    )
