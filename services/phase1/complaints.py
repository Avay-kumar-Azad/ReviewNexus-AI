"""Local, review-level multi-label detection. Return rule IDs, never review excerpts."""
from collections import Counter
from time import perf_counter
import re

import pandas as pd

from .loading import OUT, require, source, sync, transaction, write_json
from .nlp import normalize

METHOD = "context-v1"
TOPICS = {
    "Product quality": (r"quality|build|material|finish|durability", r"flimsy|cheaply made|fell apart"),
    "Battery": (r"battery(?: life| backup)?|charging", r"drains? (?:too )?(?:fast|quickly)|dies quickly|won't charge|doesn't charge|not charging"),
    "Display": (r"display|screen|touchscreen", r"flicker(?:s|ing)?|dead pixels?|black screen|screen bleed"),
    "Camera": (r"camera|photos?|pictures?", r"blurry|out of focus|grainy"),
    "Delivery delays": (r"delivery|shipping|delivered|arrived|shipment", r"late|slow|delay(?:ed)?|never arrived|took forever"),
    "Packaging damage": (r"packaging|packing|box|package", r"crushed|damaged|torn|dented|broken|open on arrival"),
    "Pricing": (r"price|pricing|cost|value for money", r"too high|too expensive|overpriced|not worth (?:it|the money|the price)"),
    "Product defects": (r"device|unit|product|phone|laptop|speaker|headphones?|watch|tv", r"defective|faulty|stopped working|doesn't work|not working|broke down|dead on arrival"),
    "Customer service": (r"customer (?:service|care|support)|tech support|service cent(?:er|re)|support team", r"unhelpful|rude|unresponsive|ignored|no response"),
    "Refund and replacement": (r"refund|replacement|return policy|return request", r"refused|denied|rejected|delayed|no refund|never received|still waiting"),
}
GENERAL = r"bad|poor|terrible|worst|awful|horrible|disappointing|useless|issues?|problems?|not good|not great"
GAP = r"(?:\s+[\w']+){0,3}\s+"
# Self-contained cues which imply a topic even when the noun is absent.
DIRECT = {
    "Product quality": r"flimsy|cheaply made|fell apart",
    "Battery": r"won't charge|doesn't charge|not charging",
    "Display": r"dead pixels?|screen bleed|black screen",
    "Delivery delays": r"never arrived",
    "Pricing": r"overpriced|too expensive|not worth (?:it|the money|the price)",
    "Product defects": r"defective|faulty|stopped working|dead on arrival",
    "Refund and replacement": r"no refund|refund denied",
}
RULES = {}
for topic, (noun, cue) in TOPICS.items():
    negative = cue if topic == "Delivery delays" else cue + "|" + GENERAL
    pair = f"(?:{noun}){GAP}(?:{negative})|(?:{negative}){GAP}(?:{noun})"
    RULES[topic] = re.compile(r"\b(?:" + pair + ("|" + DIRECT[topic] if topic in DIRECT else "") + r")\b")
NEGATED = re.compile(r"\b(?:no|not|never|without|isn't|wasn't|aren't|don't|didn't|hardly|zero|free of)(?:\s+[\w']+){0,2}\s*$")
SAFE = re.compile(r"\b(?:no|without|zero|never had|haven't had|didn't have|not any) (?:\w+ ){0,3}(?:issues?|problems?|damage|delays?|defects?|complaints?)\b|\bnot (?:bad|poor|late|slow|damaged|defective|overpriced|faulty)\b|\b(?:issues?|problems?) (?:resolved|fixed)\b")
SPLIT = re.compile(r"[.!?;,\n]+|\b(?:but|however|although|yet|whereas|and)\b")


def detect(text):
    found = {}
    for clause in SPLIT.split(normalize(text)):
        clause = SAFE.sub(" ; ", clause)
        for topic, rule in RULES.items():
            if topic in found:
                continue
            for match in rule.finditer(clause):
                if NEGATED.search(clause[:match.start()]):
                    continue
                found[topic] = "direct" if topic in DIRECT and re.fullmatch(DIRECT[topic], match[0]) else "topic_context"
                break
    return found


def assess(data):
    started = perf_counter()
    evidence = [detect(s) for s in data.review_text]
    distribution = Counter(t for tags in evidence for t in tags)
    affected = sum(bool(tags) for tags in evidence)
    stats = {"affected": affected, "associations": sum(distribution.values()),
             "rate_pct": 100*affected/len(data), "topics": dict(distribution),
             "seconds": perf_counter()-started, "method": METHOD}
    # Deterministic stratified stress audit, separate from human ground truth.
    sample = data[["platform","sentiment"]].reset_index(drop=True).copy()
    sample["detected"] = [bool(x) for x in evidence]
    audit = []
    for keys, subset in sample.groupby(["platform","sentiment","detected"]):
        ids = subset.sample(min(40,len(subset)), random_state=42).index
        cases = data.review_text.iloc[ids]
        stable = sum(detect("  " + s + "  ") == evidence[i] for i,s in zip(ids,cases))
        negation = sum(bool(re.search(r"\b(no|not|never|without)\b", normalize(s))) for s in cases)
        audit.append([*keys,len(subset),len(ids),stable,negation])
    pd.DataFrame(audit, columns=["platform","proxy","detected","population","sample",
                 "stable_whitespace","negation_present"]).to_csv(OUT/"complaint_audit.csv",index=False)
    # Check topic coverage and sensitivity to negation/formatting without exporting text.
    checks = []
    for name in TOPICS:
        subset = sample.loc[[name in tags for tags in evidence]]
        ids = subset.sample(min(30,len(subset)), random_state=42).index
        styles = Counter(evidence[i][name] for i in ids)
        stable = sum(name in detect(data.review_text.iloc[i].upper()) for i in ids)
        checks.append([name,len(ids),styles["direct"],styles["topic_context"],stable,
                       int(sample.loc[ids,"sentiment"].eq("Positive").sum())])
    pd.DataFrame(checks,columns=["issue","sample","direct","context","stable_case",
                                "positive_proxy"]).to_csv(OUT/"topic_audit.csv",index=False)
    write_json(OUT/"complaints.json", stats)
    return evidence, stats


def publish(apply=False):
    data = source()
    evidence, stats = assess(data)
    print(stats)
    for mode in ([False, True, False] if apply else [False]):
        with transaction(mode) as conn:
            labels = dict(conn.execute("SELECT complaint_name,complaint_category_id FROM public.complaint_categories").fetchall())
            require(set(labels) == set(TOPICS), "Complaint taxonomy drift")
            require(conn.execute("SELECT count(*) FROM public.review_complaints WHERE confidence IS NOT NULL").fetchone()[0] == 0,
                    "Unexpected complaint confidence")
            rows = [(rid, labels[name], METHOD) for rid, tags in zip(data.review_id,evidence) for name in tags]
            metrics = {}
            sync(conn, "review_complaints", rows, 2, mode, metrics)
        print(metrics)
        if mode:
            write_json(OUT/"complaint_load.json",metrics)
