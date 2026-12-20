"""Patch only import partitions, existing measures and visual metadata, preserving the project."""

import json
from pathlib import Path
from powerbi.build import BASE, PRIVATE, MODEL, REPORT, fields, write
from powerbi.navigation import active
from powerbi.report import PAGES, literal, prop

ALIASES = {
    "Total Reviews": "Reviews",
    "Total Products": "Products",
    "Known Brands": "Brands",
    "Average Rating": "Mean rating",
    "Customer Satisfaction Percentage": "Satisfied",
    "Detected Complaint Rate": "Issue rate",
    "Complaint-Flagged Reviews": "Flagged reviews",
    "Reviews With Multiple Complaints": "Multiple issues",
    "Rating Proxy and Prediction Agreement": "Proxy agreement",
    "Latest Approved AI Insight Date": "Brief date (UTC)",
    "Total Categories": "Categories",
    "Minimum Reviews": "Min. reviews",
    "Complaint Associations": "Issue links",
    "Positive Rating Proxy Reviews": "Positive",
    "Negative Rating Proxy Reviews": "Negative",
    "Neutral Rating Proxy Reviews": "Neutral",
    "Neutral-Class F1": "Neutral F1",
    "Held-Out Accuracy": "Test accuracy",
    "Held-Out Macro F1": "Test macro F1",
    "Amazon Satisfaction Percentage": "Amazon satisfied",
    "Flipkart Satisfaction Percentage": "Flipkart satisfied",
    "Amazon Average Rating": "Amazon stars",
    "Flipkart Average Rating": "Flipkart stars",
}


def val(n):
    return {"expr": {"Literal": {"Value": str(n) + "D"}}}


def fix_visual(v, page):
    kind = v["visualType"]
    if kind == "pageNavigator":
        return
    props = v.setdefault("visualContainerObjects", {})
    title = props["title"][0]["properties"]
    title["fontSize"] = val(11 if kind in ("card", "slicer") else 13)
    props["background"] = prop(
        show=literal(True),
        color={"solid": {"color": literal("#FFFFFF")}},
        transparency=val(0),
    )
    if kind == "card":
        name = v["query"]["queryState"]["Values"]["projections"][0]["field"]["Measure"][
            "Property"
        ]
        note = name == "Insight Status"
        caption = (
            "Stored Gemini  /  " + page + "  •  full sample, independent of filters"
            if note
            else ALIASES.get(name, name)
        )
        title["text"] = literal(caption)
        props["background"][0]["properties"]["color"]["solid"]["color"] = literal(
            "#EDE9FE" if note else "#FFFFFF"
        )
        v["objects"] = dict(
            categoryLabels=prop(show=literal(False)),
            labels=prop(fontSize=val(14 if note else 24), labelDisplayUnits=val(0)),
        )
    if kind == "slicer":
        v["objects"]["header"] = prop(show=literal(False))
        col = v["query"]["queryState"]["Values"]["projections"][0]["field"]["Column"][
            "Property"
        ]
        title["text"] = literal(
            {
                "yr": "Year • dated only",
                "minimum": "Minimum reviews",
                "product_label": "Product",
                "proxy": "Rating proxy",
                "issue": "Detected issue",
                "scope": "Scope",
            }.get(col, col.title())
        )
    if kind == "card" and name == "Insight Status":
        v["visualContainerObjects"]["title"][0]["properties"]["fontSize"] = val(10)
        # Give each narrative card its own disconnected topic filter.
        return {
            "filters": [
                {
                    "name": "topicScope",
                    "field": {
                        "Column": {
                            "Expression": {"SourceRef": {"Entity": "Briefs"}},
                            "Property": "topic",
                        }
                    },
                    "type": "Categorical",
                    "filter": {
                        "Version": 2,
                        "From": [{"Name": "b", "Entity": "Briefs", "Type": 0}],
                        "Where": [
                            {
                                "Condition": {
                                    "In": {
                                        "Expressions": [
                                            {
                                                "Column": {
                                                    "Expression": {
                                                        "SourceRef": {"Source": "b"}
                                                    },
                                                    "Property": "topic",
                                                }
                                            }
                                        ],
                                        "Values": [
                                            [{"Literal": {"Value": "'" + page + "'"}}]
                                        ],
                                    }
                                }
                            }
                        ],
                    },
                }
            ]
        }


def repair():
    path = MODEL / "model.bim"
    model = json.loads(path.read_bytes())
    ts = model["model"]["tables"]
    assert len(ts) == 11 and sum(len(t.get("measures", [])) for t in ts) == 63
    definitions = {t: (spec, exp) for t, spec, exp, _ in active()}
    for t in ts:
        name = t["name"]
        spec, exp = definitions[name]
        assert {c["name"] for c in t["columns"]} == set(fields(spec))
        assert len(t["partitions"]) == 1 and "Value.NativeQuery" not in exp
        t["partitions"][0]["source"]["expression"] = exp
        if name != "Briefs":
            write(BASE / "navigation" / (name + ".m"), exp)
        if name == "Briefs":
            for col in t["columns"]:
                if col["name"] == "approved":
                    col["formatString"] = "yyyy-MM-dd HH:mm"
        for measure in t.get("measures", []):
            label = measure["name"]
            if label == "Latest Approved AI Insight Date":
                measure["formatString"] = "yyyy-MM-dd HH:mm"
            if label == "Average Rating":
                measure["formatString"] = "0.0000"
            if label in ("Customer Satisfaction Percentage", "Detected Complaint Rate"):
                measure["formatString"] = "0.0000%"
            if label == "Insight Status":
                measure["expression"] = (
                    """COALESCE(SELECTEDVALUE('Briefs'[summary]),"Select a matching topic on the insights page")"""
                )
    changes = []
    for p in (REPORT / "definition/pages").glob("*/page.json"):
        title = json.loads(p.read_bytes())["displayName"]
        assert title in [e[0] for e in PAGES]
        for file in p.parent.glob("visuals/*/visual.json"):
            body = json.loads(file.read_bytes())
            filt = fix_visual(body["visual"], title)
            if filt:
                body["filterConfig"] = filt
            changes.append((file, body))
    assert len(changes) == 95
    write(path, model)
    for file, body in changes:
        write(file, body)
    print("Patched", len(ts), "partitions and checked", len(changes), "visuals")


if __name__ == "__main__":
    repair()
