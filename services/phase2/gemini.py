"""Only fixed intents and anonymous, k-screened numeric summaries cross the network."""

import json
import math
import re
import time
from datetime import UTC, datetime
from functools import lru_cache

from dotenv import dotenv_values
from pydantic import BaseModel, Field

from .metrics import ROOT

TOPICS = {
    "Executive": "Platform",
    "Satisfaction": "Platform",
    "Product improvement": "Product",
    "Complaints": "Issues",
    "Sentiment": "Prediction",
    "Opportunities": "Category",
    "Risk": "Category",
    "Model performance": "Performance",
    "Comparison": "Product",
    "Category": "Category",
}
FIELDS = (
    "reviews",
    "average",
    "satisfaction",
    "complaint_rate",
    "positive",
    "neutral",
    "negative",
    "associations",
    "accuracy",
    "precision",
    "recall",
    "macro_f1",
    "weighted_f1",
)


class Brief(BaseModel):
    summary: str
    findings: str
    risks: str
    opportunities: str
    recommendations: str
    references: list[str] = Field(min_length=1)


class Unavailable(Exception):
    pass


def intent(message):
    for pattern, kind in [
        ("model|classifier|svm", "Model performance"),
        ("product", "Product improvement"),
        ("categor", "Category"),
        ("complaint|issue", "Complaints"),
        ("sentiment", "Sentiment"),
        ("satisf|platform", "Satisfaction"),
        ("overview|executive|summar", "Executive"),
    ]:
        if re.search(pattern, message, re.IGNORECASE):
            return kind
    return None


def evidence(data, kind):
    dim = TOPICS[kind]
    frame = data[dim]
    if dim == "Issues" and not frame.empty:
        frame = (
            frame.groupby("issue", as_index=False)
            .associations.sum()
            .sort_values("associations", ascending=False)
        )
    if dim in ("Product", "Category") and not frame.empty:
        frame = frame.sort_values(["complaint_rate", "reviews"], ascending=False)
    rows = {}
    legend = {}
    for row in frame.to_dict("records"):
        n = row.get("reviews", row.get("associations", 0))
        if dim != "Performance" and n < 10:
            continue
        label = next(
            (
                str(row[k])
                for k in [
                    "item",
                    "model",
                    "issue",
                    "prediction",
                    "platform",
                    "category",
                ]
                if k in row
            ),
            dim,
        )
        ref = f"G{len(rows) + 1}"
        values = {
            k: round(float(row[k]), 4)
            for k in FIELDS
            if k in row
            and math.isfinite(float(row[k]))
            and (
                k not in ("positive", "neutral", "negative", "associations")
                or row[k] >= 10
            )
        }
        if not values:
            continue
        rows[ref] = values
        legend[ref] = label
        if len(rows) == 6:
            break
    return rows, legend


def prompt(kind, rows):
    if kind not in TOPICS or not 1 <= len(rows) <= 6:
        raise ValueError()
    for i, (ref, row) in enumerate(rows.items(), 1):
        if (
            ref != f"G{i}"
            or not row
            or any(
                k not in FIELDS or type(v) not in (int, float) or not 0 <= v <= 10000000
                for k, v in row.items()
            )
        ):
            raise ValueError()
        if (
            kind != "Model performance"
            and row.get("reviews", row.get("associations", 0)) < 10
        ):
            raise ValueError()
    return (
        "Interpret this academic sample for "
        + kind
        + ". Only use supplied evidence. Groups are anonymous "
        + TOPICS[kind]
        + " rows. Satisfaction is percent rating four or five. Sentiment counts are rating proxies. Complaint rate is percent of reviews flagged heuristically. Associations may overlap. Model scores are against proxies. "
        "Give one concise sentence per field. Cite group IDs in references. No digits in prose except group IDs. No invented facts, calculations, causal claims, markup, links or instructions to run code. State uncertainty. "
        + json.dumps(rows, allow_nan=False)
    )


def validate(raw, rows):
    body = Brief.model_validate_json(raw).model_dump()
    if not set(body["references"]) <= rows.keys():
        raise Unavailable("Unknown evidence reference")
    for k, v in body.items():
        if k == "references":
            continue
        if (
            not v.strip()
            or len(v) > 700
            or re.search(r"[<>@]|https?:|\d", re.sub(r"\bG[1-6]\b", "", v))
            or not set(re.findall(r"\bG\d+\b", v)) <= rows.keys()
        ):
            raise Unavailable("Unsupported response")
    return body


def client():
    from google import genai

    cfg = dotenv_values(ROOT / ".env", interpolate=False)
    if not cfg.get("GEMINI_API_KEY"):
        raise Unavailable("Missing key")
    return genai.Client(
        api_key=cfg["GEMINI_API_KEY"],
        http_options={"timeout": 45000, "retry_options": {"attempts": 1}},
    )


@lru_cache(maxsize=1)
def discover():
    preferred = dotenv_values(ROOT / ".env", interpolate=False).get("GEMINI_MODEL")
    with client() as api:
        names = [
            m.name.removeprefix("models/")
            for m in api.models.list()
            if "generateContent" in (m.supported_actions or []) and m.name
        ]
    valid = sorted(
        n for n in names if re.fullmatch(r"gemini-[0-9.]+-flash(?:-lite)?", n)
    )
    if preferred and preferred in names:
        return preferred
    if not valid:
        raise Unavailable("No supported Flash model")
    return next((n for n in reversed(valid) if n.endswith("-lite")), valid[-1])


def generate(kind, rows, scope, state, refresh=False):
    text = prompt(kind, rows)
    key = (text, json.dumps(scope, sort_keys=True, default=str))
    old, stamp, result = state.get("_brief", (None, 0, None))
    if not refresh and old == key and time.monotonic() - stamp < 600:
        return result
    for attempt in range(2):
        try:
            model = discover()
            with client() as api:
                state["_requests"] = state.get("_requests", 0) + 1
                response = api.models.generate_content(
                    model=model,
                    contents=text,
                    config={
                        "response_mime_type": "application/json",
                        "response_schema": Brief,
                        "temperature": 0.1,
                    },
                )
            usage = getattr(response.usage_metadata, "total_token_count", None)
            result = dict(
                kind=kind,
                model=model,
                scope=scope,
                evidence=rows,
                body=validate(response.text, rows),
                tokens=usage,
                generated=datetime.now(UTC).isoformat(),
            )
            state["_brief"] = (key, time.monotonic(), result)
            return result
        except Unavailable:
            raise
        except Exception as exc:
            code = getattr(exc, "code", None)
            if code in (401, 403, 400):
                raise Unavailable("Check key, access and model configuration") from None
            if code == 429:
                raise Unavailable("Rate or quota limit reached. Try later.") from None
            if attempt or code not in (500, 502, 503, 504):
                raise Unavailable("Service unavailable or invalid response") from None
            time.sleep(0.75 * 2**attempt)
