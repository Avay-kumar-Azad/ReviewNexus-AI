"""Unicode text features and exact threshold joins for leakage control."""
from collections import Counter, defaultdict
from pathlib import Path
import re
import unicodedata

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline

from config import MODELS_DIR
from services.etl.extract_service import calculate_checksum

MODEL = MODELS_DIR / "sentiment_pipeline.joblib"
STOP = frozenset("a an the this that these those is are was were of to and for in on at it".split())
TOKEN = re.compile(r"\w+(?:'\w+)*|[^\w\s]", re.UNICODE)


def normalize(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing review text")
    return " ".join(unicodedata.normalize("NFKC", value).casefold().replace("’", "'").split())


def tokenize(value):
    words = TOKEN.findall(normalize(value))
    return [w for w in words if w not in STOP] or words


def pipeline(estimator):
    return Pipeline([("tfidf", TfidfVectorizer(tokenizer=tokenize, token_pattern=None,
                     lowercase=False, ngram_range=(1, 2), min_df=2, max_features=45000,
                     sublinear_tf=True)), ("classifier", estimator)])


def groups(texts):
    """Union near matches with >=4/5 Jaccard on normalized lexical token sets.

    Prefix filtering in global rare-first order is complete at this threshold.
    Store a single representative per identical set, including reordered copies.
    """
    vocab = {}
    signatures, representatives, docs, freq = {}, [], [], Counter()
    for text in texts:
        tokens = tokenize(text)
        lexical = [w for w in tokens if w[0].isalnum()] or tokens
        signature = frozenset(vocab.setdefault(w, len(vocab)) for w in lexical)
        if signature not in signatures:
            signatures[signature] = len(docs)
            docs.append(signature)
            freq.update(signature)
        representatives.append(signatures[signature])
    parent = list(range(len(docs)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    index = defaultdict(list)
    for i in sorted(range(len(docs)), key=lambda j: len(docs[j])):
        words = docs[i]
        prefix = sorted(words, key=lambda w: (freq[w], w))[:len(words)-(4*len(words)+4)//5+1]
        candidates = set()
        for w in prefix:
            candidates.update(index[w])
            index[w].append(i)
        for j in candidates:
            other = docs[j]
            if 5*len(other) < 4*len(words) or root(i) == root(j):
                continue
            if 9*len(words.intersection(other)) >= 4*(len(words)+len(other)):
                parent[root(j)] = root(i)
    return [root(i) for i in representatives]


def load_model(path=MODEL):
    """Only use trusted, locally generated artifacts and metadata."""
    import json
    path = Path(path)
    meta = json.loads(path.with_suffix(".json").read_text(encoding="utf8"))
    if calculate_checksum(path) != meta["sha256"]:
        raise ValueError("Model checksum mismatch")
    return joblib.load(path)


def predict(texts, model=None):
    values = [normalize(x) for x in texts]
    if not values:
        raise ValueError("Empty prediction batch")
    return (model if model is not None else load_model()).predict(values).tolist()
