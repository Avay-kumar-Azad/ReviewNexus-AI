"""Independent numeric targets for the bulk DAX query. Does not execute DAX."""

import json
from powerbi.build import PRIVATE, DAX, write


def targets():
    d = json.loads((PRIVATE / "reconciliation.json").read_bytes())
    n = d["reviews"]
    a = d["markets"]["Amazon"]
    b = d["markets"]["Flipkart"]
    m = json.loads((PRIVATE.parent / "phase1/model.json").read_bytes())
    vals = {
        "Total Reviews": n,
        "Sample Reviews": n,
        "Total Products": d["products"],
        "Total Platforms": len(d["platforms"]),
        "Total Categories": d["categories"],
        "Known Brands": d["brands"],
        "Average Rating": d["rating"],
        "Satisfied Reviews": d["proxy"]["Positive"],
        "Customer Satisfaction Percentage": d["proxy"]["Positive"] / n,
        "Dissatisfied Reviews": d["proxy"]["Negative"],
        "Dissatisfaction Percentage": d["proxy"]["Negative"] / n,
        "Review Share Percentage": 1,
        "Predicted Reviews": sum(d["prediction"].values()),
        "Prediction Coverage Percentage": sum(d["prediction"].values()) / n,
        "Rating Proxy and Prediction Agreement": d["agreement"] / n,
        "Minimum Reviews": 10,
        "Product Review Count": n,
        "Eligible Satisfaction": d["proxy"]["Positive"] / n,
        "Eligible Rating": d["rating"],
        "Eligible Complaint Rate": d["flagged"] / n,
        "Complaint-Flagged Reviews": d["flagged"],
        "Complaint Associations": d["associations"],
        "Detected Complaint Rate": d["flagged"] / n,
        "Complaint Association Share": 1,
        "Reviews With Multiple Complaints": d["multiple"],
        "Dated Reviews": d["dated"],
        "Date Coverage Percentage": d["dated"] / n,
        "Missing Brand Reviews": d["missing"],
        "Missing Brand Percentage": d["missing"] / n,
        "Dated Complaint Rate": a["flagged"] / d["dated"],
        "Satisfaction Difference in Percentage Points": a["satisfaction"]
        - b["satisfaction"],
        "Held-Out Accuracy": m["test"]["accuracy"],
        "Held-Out Macro F1": m["test"]["macro avg"]["f1-score"],
        "Neutral-Class F1": m["test"]["Neutral"]["f1-score"],
        "Majority Baseline Accuracy": m["baseline"]["accuracy"],
        "Latest Approved AI Insight Date": None,
        "Insight Status": "No approved brief · refresh only",
    }
    for p, v in d["markets"].items():
        vals[p + " Reviews"] = d["platforms"][p]
        vals[p + " Average Rating"] = v["rating"]
        vals[p + " Satisfaction Percentage"] = v["satisfaction"] / 100
    for k in d["proxy"]:
        for label, group in [(k + " Rating Proxy", "proxy"), ("ML " + k, "prediction")]:
            vals[label + " Reviews"] = d[group][k]
            vals[label + " Percentage"] = d[group][k] / n
    for k in [
        "Product Satisfaction Rank",
        "Category Satisfaction Rank",
        "Complaint Category Rank",
        "Monthly Review Count",
        "Monthly Review Change",
    ]:
        vals[k] = None
    vals["Cumulative Complaint Associations"] = (
        sum(v for v in d["issues"].values() if v >= d["associations"]) or None
    )
    vals["Cumulative Complaint Percentage"] = None
    vals["Previous Month Reviews"] = (
        "Compare in a single month context, excluding undated observations"
    )
    assert set(vals) == set(DAX), set(DAX) ^ set(vals)
    write(PRIVATE / "measure_targets.json", vals)


if __name__ == "__main__":
    targets()
