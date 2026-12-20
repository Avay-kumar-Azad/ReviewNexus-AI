"""Offline structural tests and opt-in read-only reconciliation."""

import json, os, zipfile
from pathlib import Path
import pytest
from powerbi.build import BASE, PRIVATE, MODEL, QUERIES, DAX, REL, fields, tables
from powerbi.report import PAGES, THEME


def test_imports():
    assert len(QUERIES) == 9
    for t, spec, exp, _ in tables():
        assert (
            exp == (BASE / "power_query" / f"{t}.m").read_text(encoding="utf8").strip()
        )
        if t in QUERIES:
            sql = QUERIES[t][0]
            assert sql.startswith("select ") and "Value.NativeQuery" in exp
            assert (BASE / "sql" / f"{t}.sql").read_text(encoding="utf8").strip() == sql
            for field in fields(spec):
                assert '"' + field + '"' in exp


def test_model_shape():
    names = {t: set(fields(spec)) for t, spec, _, _ in tables()}
    assert len(names) == 11 and len(REL) == 7
    for a, b, c, d in REL:
        assert b in names[a] and d in names[c]
    assert {a for a, b, c, d in REL if c == "Issues"} == {"Associations"}


def test_measures():
    assert len(DAX) >= 54
    assert "DISTINCTCOUNT" in DAX["Complaint-Flagged Reviews"]["expression"]
    assert "DIVIDE" in DAX["Detected Complaint Rate"]["expression"]
    for m in DAX.values():
        exp = m["expression"]
        assert exp.count("(") == exp.count(")") and m["displayFolder"]


def test_privacy():
    for t, _, exp, _ in tables():
        for token in [
            "customer_id",
            "review_text",
            "ai_insights",
            "password",
            "public.users",
            "email",
            "analysis_history",
        ]:
            assert token not in exp.lower()
        if t == "Briefs":
            assert exp.endswith("{})")


def test_theme():
    assert json.loads((BASE / "themes/ReviewNexus.json").read_bytes()) == THEME
    assert THEME["textClasses"]["title"]["fontFace"] == "Segoe UI"


@pytest.mark.parametrize("i", range(6))
def test_layout(i):
    item = json.loads((BASE / "layouts" / f"{i + 1:02}.json").read_bytes())
    assert item["page"] == PAGES[i][0]
    used = []
    columns = {t + "." + k for t, s, _, _ in tables() for k in fields(s)}
    for v in item["visuals"]:
        for group in v["bindings"].values():
            assert all(k in columns or k in DAX for k in group)
        pos = v["position"]
        x, y = pos["x"], pos["y"]
        r, b = x + pos["width"], y + pos["height"]
        assert 0 <= x < r <= 1280 and 0 <= y < b <= 720
        for l, t, w, h in used:
            assert r <= l or b <= t or x >= w or y >= h
        used.append((x, y, r, b))
    assert item["visuals"][0]["type"] == "pageNavigator"
    assert item["visuals"][-1]["bindings"]["Values"] == ["Insight Status"]


def test_integration():
    s = (BASE.parent / "components/workspace.py").read_text(encoding="utf-8-sig")
    assert "powerbi" in s and "guide.md" in s and "Publish to Web" not in s


def test_empty_evaluation_contract():
    query = next(exp for name, _, exp, _ in tables() if name == "Evaluation")
    assert query.endswith(", {})")
    assert (BASE / "navigation/Evaluation.m").read_text().strip() == query


@pytest.mark.skipif(not MODEL.exists(), reason="Generate the private project first")
def test_generated_project():
    obj = json.loads((MODEL / "model.bim").read_bytes())["model"]
    assert len(obj["tables"]) == 11 and len(obj["relationships"]) == 7
    assert all(
        x["crossFilteringBehavior"] == "oneDirection" for x in obj["relationships"]
    )


@pytest.mark.skipif(
    not (PRIVATE / "academic").exists(), reason="Private academic outputs absent"
)
def test_documents():
    for name in [
        "Synopsis.docx",
        "Viva.docx",
        "Project_Report.docx",
        "Presentation.pptx",
    ]:
        with zipfile.ZipFile(PRIVATE / "academic" / name) as z:
            assert z.testzip() is None
            if name.endswith("pptx"):
                assert (
                    20
                    <= sum(
                        x.startswith("ppt/slides/slide") and x.endswith(".xml")
                        for x in z.namelist()
                    )
                    <= 25
                )
            elif name == "Viva.docx":
                assert z.read("word/document.xml").count(b"?") >= 70
