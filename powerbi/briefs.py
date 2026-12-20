"""One explicit request for approved, aggregate-only Power BI commentary."""

from datetime import datetime, UTC
import json
from pydantic import BaseModel
from powerbi.build import PRIVATE, write
from services.phase2.gemini import client, discover
from powerbi.report import PAGES


class Note(BaseModel):
    summary: str
    findings: str
    risks: str
    opportunities: str
    recommendations: str


class Release(BaseModel):
    pages: list[Note]


def evidence():
    d = json.loads((PRIVATE / "reconciliation.json").read_text())
    p = d["markets"]
    assert min(d["platforms"].values()) >= 10
    return [
        dict(
            reviews=d["reviews"],
            mean_rating=d["rating"],
            satisfaction_pct=d["satisfaction"],
        ),
        {
            k: dict(
                n=d["platforms"][k],
                satisfaction_pct=p[k]["satisfaction"],
                products=p[k]["products"],
            )
            for k in ("Amazon", "Flipkart")
        },
        {
            k: {label: d[k][label] for label in ("Positive", "Neutral", "Negative")}
            for k in ("proxy", "prediction")
        },
        dict(
            products=d["products"],
            missing_brand_reviews=d["missing"],
            reviews=d["reviews"],
        ),
        dict(
            affected=d["flagged"],
            associations=d["associations"],
            rate_pct=d["complaint_rate"],
            multi=d["multiple"],
        ),
        dict(
            reviews=d["reviews"],
            affected=d["flagged"],
            missing_brands=d["missing"],
            proxy_prediction_agreement_count=d["agreement"],
        ),
    ]


def generate():
    target = PRIVATE / "final/approved_insights.json"
    if target.exists():
        raise FileExistsError("Release already exists")
    pages = [p[0] for p in PAGES]
    rows = evidence()
    assert all(
        type(v) in (int, float)
        for row in rows
        for val in row.values()
        for v in (val.values() if isinstance(val, dict) else [val])
    )
    prompt = (
        "Return exactly six English notes in input order for these historical sample dashboards. Each field is a concise phrase of at most eight words. Use only evidence for that page. No numerical claims, digits, links, markup, causal claims or invented data. Complaints are heuristic. Satisfaction means ratings four or five. Proxy means star label, prediction means classifier. Suggest cautious actions. "
        + json.dumps(dict(zip(pages, rows)))
    )
    model = discover()
    with client() as api:
        result = api.models.generate_content(
            model=model,
            contents=prompt,
            config=dict(
                response_mime_type="application/json",
                response_schema=Release,
                temperature=0.1,
            ),
        )
    notes = Release.model_validate_json(result.text).pages
    assert len(notes) == 6
    now = datetime.now(UTC).isoformat()
    release = []
    for title, note, row in zip(pages, notes, rows):
        for v in note.model_dump().values():
            assert (
                v.strip()
                and len(v) <= 240
                and not any(c.isdigit() or c in "<>@" for c in v)
                and "://" not in v
            )
        release.append(
            dict(
                topic=title,
                approved=now,
                generator=model,
                scope="Full historical sample. Stored snapshot, independent of slicers.",
                limitations="Heuristic issues and rating proxies. Verify independently.",
                evidence=row,
                **note.model_dump(),
            )
        )
    write(target, release)
    print(
        model,
        now,
        len(release),
        getattr(result.usage_metadata, "total_token_count", None),
    )


if __name__ == "__main__":
    try:
        generate()
    except Exception as e:
        print(type(e).__name__, getattr(e, "code", None))
        raise SystemExit(1) from None
