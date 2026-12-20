"""Bounded uploads and local aggregate reports."""

import csv
import io
import re
import zipfile
from datetime import UTC, datetime
from functools import lru_cache

import pandas as pd
from defusedxml import ElementTree


@lru_cache(maxsize=1)
def model():
    from services.phase1 import nlp

    return nlp.load_model()


def predict(texts):
    from services.phase1 import nlp

    return nlp.predict(texts, model())


def read(name, raw):
    if not raw or len(raw) > 2_000_000 or re.search(r"[\\/:\x00]", name):
        raise ValueError()
    buf = io.BytesIO(raw)
    if name.lower().endswith(".csv"):
        records = csv.reader(io.StringIO(raw.decode("utf-8-sig")), strict=True)
        header = next(records)
        rows = []
        for row in records:
            if len(row) != len(header) or len(rows) >= 2000 or len(header) > 40:
                raise ValueError()
            rows.append(row)
    elif name.lower().endswith(".xlsx"):
        with zipfile.ZipFile(buf) as z:
            if (
                len(z.filelist) > 100
                or sum(f.file_size for f in z.filelist) > 10_000_000
            ):
                raise ValueError()
            for f in z.filelist:
                if ".." in f.filename or f.filename.lower().endswith(".bin"):
                    raise ValueError()
                if f.filename.endswith((".xml", ".rels")):
                    root = ElementTree.fromstring(z.read(f), forbid_dtd=True)
                    if any(
                        el.get("TargetMode") == "External" or el.tag.endswith("}f")
                        for el in root.iter()
                    ):
                        raise ValueError()
        from openpyxl import load_workbook

        book = load_workbook(buf, read_only=True, keep_links=False)
        try:
            sheet = book.worksheets[0]
            if (
                not sheet.max_row
                or sheet.max_row > 2001
                or not sheet.max_column
                or sheet.max_column > 40
            ):
                raise ValueError()
            header, *rows = sheet.iter_rows(values_only=True)
        finally:
            book.close()
    else:
        raise ValueError()
    if (
        not rows
        or len(header) < 2
        or len(set(header)) != len(header)
        or not all(isinstance(x, str) and x.strip() for x in header)
    ):
        raise ValueError()
    return pd.DataFrame(rows, columns=header).replace(r"^\s*$", pd.NA, regex=True)


def analyze(frame, body, stars):
    from services.phase1 import complaints

    if body == stars:
        raise ValueError()
    values = frame[body]
    valid = values.map(lambda v: isinstance(v, str) and 0 < len(v.strip()) <= 5000)
    ratings = pd.to_numeric(
        frame[stars].map(lambda x: None if isinstance(x, bool) else x), errors="coerce"
    )
    out = pd.DataFrame(
        dict(
            row=range(1, len(frame) + 1),
            duplicate=frame.duplicated(keep=False),
            valid_text=valid,
            valid_rating=ratings.isin(range(1, 6)),
        )
    )
    out["prediction"] = pd.Series(index=frame.index, dtype="string")
    if valid.any():
        out.loc[valid, "prediction"] = predict(values[valid].tolist())
    out["issues"] = values[valid].map(lambda v: ", ".join(complaints.detect(v)))
    return out


def safe(v):
    if isinstance(v, dict):
        v = str(v)
    if isinstance(v, str):
        v = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", v)
        if v.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + v
    return v


def export(data, fmt, scope):
    meta = pd.DataFrame(
        {
            "Notes": [
                datetime.now(UTC).isoformat(),
                scope,
                "Sample only. Satisfaction = percent rated 4 or 5. Sentiment uses rating proxies unless marked prediction.",
                "Complaint rate = percent flagged by heuristics. Associations overlap. Dates exclude unknowns.",
                "Brand and product tables show up to 100 highest-volume groups. Model scores use proxy labels.",
            ]
        }
    )
    tables = {
        k: f.map(safe) for k, f in {"Context": meta, **data}.items() if not f.empty
    }
    buf = io.BytesIO()
    if fmt == "CSV":
        return "\n".join(
            k + "\n" + v.to_csv(index=False) for k, v in tables.items()
        ).encode("utf-8-sig")
    if fmt == "Excel":
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            for k, v in tables.items():
                v.to_excel(writer, sheet_name=k, index=False)
    elif fmt == "PDF":
        from textwrap import wrap

        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.pdfgen.canvas import Canvas

        doc = Canvas(buf, pagesize=landscape(A4))
        y = 0
        for k, v in tables.items():
            for row in v.to_dict("records"):
                for line in wrap(
                    "   |   ".join(f"{a} = {b}" for a, b in row.items()), 125
                ):
                    if y < 45:
                        if y:
                            doc.showPage()
                        doc.setFillColor("#7C3AED")
                        doc.setFont("Helvetica-Bold", 15)
                        doc.drawString(32, 555, "ReviewNexus AI   /   " + k)
                        doc.setFillColor("#0F172A")
                        doc.setFont("Courier", 9)
                        y = 525
                    doc.drawString(32, y, k + "   " + line)
                    y -= 13
                y -= 6
        doc.save()
    else:
        raise ValueError()
    return buf.getvalue()
