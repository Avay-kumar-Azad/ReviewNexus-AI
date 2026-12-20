"""Deterministic fictional orders. No external records or model required."""

import sqlite3
from contextlib import closing

import pandas as pd

STORES = ("North Arcade", "Orchard Lane")
CATEGORIES = ("Audio", "Lighting", "Travel")
ISSUES = ("Delivery", "Packaging", "Durability")


def examples():
    """Generate six months of integer ratings and optional issue flags."""
    for store_index, store in enumerate(STORES):
        for category_index, category in enumerate(CATEGORIES):
            for month in range(1, 7):
                for i in range(24 + month + category_index * 2):
                    seed = (i * 17 + month * 13 + category_index * 31) % 100
                    score = seed + (month - 3) * 2 - 7 * store_index
                    rating = 1 + sum(score >= edge for edge in (5, 13, 27, 60))
                    issue = None
                    if rating <= 3 and i % 5:
                        issue = ISSUES[(i + month + store_index + category_index) % 3]
                    yield store, category, month, rating, issue


def analyze(store="All", category="All"):
    """Aggregate a fresh in-memory fixture using bound SQL parameters."""
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE sample(store TEXT, category TEXT, month INT, rating INT, issue TEXT)")
        db.executemany("INSERT INTO sample VALUES (?, ?, ?, ?, ?)", examples())
        frame = pd.read_sql_query(
            """
            SELECT store, category, month, rating, issue, COUNT(*) AS reviews
            FROM sample
            WHERE (:store = 'All' OR store = :store)
              AND (:category = 'All' OR category = :category)
            GROUP BY store, category, month, rating, issue
            ORDER BY store, category, month, rating, issue
            """,
            db,
            params={"store": store, "category": category},
        )
    return frame.assign(
        satisfied=frame.reviews.where(frame.rating >= 4, 0),
        flagged=frame.reviews.where(frame.issue.notna(), 0),
        stars=frame.rating * frame.reviews,
    )


def breakdown(frame, field):
    totals = frame.groupby(field)[["reviews", "satisfied", "flagged", "stars"]].sum()
    return pd.DataFrame({
        "Reviews": totals.reviews,
        "Average rating": (totals.stars / totals.reviews).round(2),
        "Satisfied (%)": (100 * totals.satisfied / totals.reviews).round(1),
        "Flagged": totals.flagged,
    }).reset_index()
