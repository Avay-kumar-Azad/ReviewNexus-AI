"""Exercise the production connector replacement and local publication boundary."""

import json
import pytest
from powerbi.build import PRIVATE, fields, BASE, DAX
from powerbi.navigation import active, briefing
from powerbi.report import PAGES
from powerbi.briefs import evidence


@pytest.mark.parametrize(
    "name,spec,exp,description", list(active()), ids=[x[0] for x in active()]
)
def test_safe_partition(name, spec, exp, description):
    assert "Value.NativeQuery" not in exp and "Query=" not in exp
    assert not any(
        term in exp.lower()
        for term in (
            "password",
            "review_text",
            "customer_id",
            "ai_insights",
            "analysis_history",
            "public.users",
        )
    )
    if name not in ("Briefs", "Evaluation", "Threshold"):
        assert "PostgreSQL.Database(ServerName, DatabaseName" in exp
        assert '[Schema="public", Item=' in exp
        assert (BASE / "navigation" / f"{name}.m").read_text(
            encoding="utf8"
        ).strip() == exp
        for k in fields(spec):
            assert '"' + k + '"' in exp
    if name == "Reviews":
        assert exp.count("JoinKind.LeftOuter") == 2 and "Table.Distinct(Sorted" in exp
    if name == "Calendar":
        assert "List.RemoveNulls" in exp and "List.Dates" in exp


def test_embedded_topics():
    p = PRIVATE / "final/approved_insights.json"
    if not p.exists():
        assert briefing("empty") == "empty"
        return
    rows = json.loads(p.read_bytes())
    assert [r["topic"] for r in rows] == [page[0] for page in PAGES]
    assert [r["evidence"] for r in rows] == evidence()
    assert all(r["approved"] and r["generator"] and r["limitations"] for r in rows)
    exp = next(v[2] for v in active() if v[0] == "Briefs")
    assert all(r["topic"] in exp for r in rows)


def test_project_contract():
    assert len(DAX) == 63
    assert (
        sum(
            len(json.loads(p.read_bytes())["visuals"])
            for p in (BASE / "layouts").glob("*.json")
        )
        == 95
    )
