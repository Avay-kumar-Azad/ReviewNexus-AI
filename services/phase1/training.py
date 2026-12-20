"""One model-selection split and a sealed final evaluation split."""
from collections import Counter
import json
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from sklearn.utils.class_weight import compute_sample_weight
from threadpoolctl import threadpool_limits

from services.etl.extract_service import calculate_checksum
from .nlp import MODEL, groups, pipeline, predict
from .loading import OUT, require, source, write_json, sync, transaction

LABELS = ["Negative", "Neutral", "Positive"]
SEED = 42


def split(text, labels):
    g = np.array(groups(text))
    folds = list(StratifiedGroupKFold(5, shuffle=True, random_state=SEED).split(text, labels, g))
    test, validation = folds[0][1], folds[1][1]
    train = np.concatenate([f[1] for f in folds[2:]])
    parts = {"train": train, "validation": validation, "test": test}
    require(sum(len(set(g[idx])) for idx in parts.values()) == len(set(g)), "Group overlap")
    return parts, g


def score(y, predicted):
    result = classification_report(y, predicted, labels=LABELS, output_dict=True, zero_division=0)
    result["accuracy"] = accuracy_score(y, predicted)
    result["matrix"] = confusion_matrix(y, predicted, labels=LABELS).tolist()
    return result


def train_models(x, y, parts):
    train, val = parts["train"], parts["validation"]
    candidates = {
        "LogisticRegression": LogisticRegression(max_iter=500, random_state=SEED, solver="liblinear"
            if len(set(y)) == 2 else "lbfgs", class_weight="balanced"),
        "MultinomialNB": MultinomialNB(alpha=.3),
        "LinearSVC": LinearSVC(class_weight="balanced", random_state=SEED, max_iter=4000),
    }
    models, results = {}, {}
    for name, estimator in candidates.items():
        model = pipeline(estimator)
        weights = {"classifier__sample_weight": compute_sample_weight("balanced", y[train])} if name == "MultinomialNB" else {}
        start = perf_counter()
        with threadpool_limits(limits=2):
            model.fit(x[train], y[train], **weights)
        fit = perf_counter()-start
        tick = perf_counter()
        guesses = model.predict(x[val])
        elapsed = perf_counter()-tick
        results[name] = dict(score(y[val], guesses), fit_seconds=fit, inference_seconds=elapsed)
        models[name] = model
        print(name, results[name]["macro avg"]["f1-score"], flush=True)
    winner = max(results, key=lambda n: (results[n]["macro avg"]["f1-score"],
                                         min(results[n][label]["f1-score"] for label in LABELS)))
    return winner, models[winner], results


def persist_scores(ids, guesses, name, version, apply):
    rows = list(zip(ids, [name]*len(ids), [version]*len(ids), guesses))
    metrics = {}
    with transaction(apply) as conn:
        require(conn.execute("SELECT count(*) FROM public.sentiment_results WHERE confidence IS NOT NULL").fetchone()[0] == 0,
                "Unexpected prediction confidence")
        sync(conn, "sentiment_results", rows, 3, apply, metrics)
    return metrics


def train():
    require(not MODEL.exists(), "Existing pipeline protected. Use predict for reruns.")
    data = source()
    x = data.review_text.to_numpy()
    y = data.sentiment.to_numpy()
    tick = perf_counter()
    parts, g = split(x, y)
    info = {"split_seconds": perf_counter()-tick, "groups": len(set(g)),
            "splits": {k: dict(Counter(y[idx])) for k,idx in parts.items()}}
    print(info, flush=True)
    name, winner, results = train_models(x, y, parts)
    test = parts["test"]
    start = perf_counter()
    guesses = winner.predict(x[test])
    info["test_seconds"] = perf_counter()-start
    majority = Counter(y[parts["train"]]).most_common(1)[0][0]
    info.update(validation=results, selected=name, test=score(y[test], guesses),
                baseline=score(y[test], [majority]*len(test)), labels=LABELS, seed=SEED)
    for group, mask in {"short": np.array([len(v)<20 for v in x[test]]),
                        "Amazon": data.platform.iloc[test].eq("Amazon").to_numpy(),
                        "Flipkart": data.platform.iloc[test].eq("Flipkart").to_numpy()}.items():
        info[group] = {"n": int(mask.sum()), "errors": int((guesses[mask]!=y[test][mask]).sum())}
    temp = MODEL.with_suffix(".tmp")
    joblib.dump(winner, temp, compress=3)
    digest = calculate_checksum(temp)
    version = "rn1-" + digest[:16]
    meta = {"model": name, "version": version, "sha256": digest, "sklearn": sklearn.__version__,
            "seed": SEED, "training": "train split only", "labels": LABELS}
    temp.replace(MODEL)
    write_json(MODEL.with_suffix(".json"), meta)
    start = perf_counter()
    all_preds = predict(x)
    info.update(meta, full_score_seconds=perf_counter()-start, predicted=dict(Counter(all_preds)))
    require(np.array_equal(np.array(all_preds)[test], guesses), "Reload mismatch")
    manifest = pd.DataFrame({"review_id":data.review_id,"group":g,"split":""})
    for k, idx in parts.items():
        manifest.loc[idx, "split"] = k
    manifest.to_csv(OUT / "split.csv", index=False)
    write_json(OUT / "model.json", info)
    print(name, info["test"]["macro avg"], flush=True)


def publish(apply=False):
    data = source()
    meta = json.loads(MODEL.with_suffix(".json").read_text())
    guesses = predict(data.review_text)
    for mode in ([False, True, False] if apply else [False]):
        metrics = persist_scores(data.review_id, guesses, meta["model"], meta["version"], mode)
        print(metrics)
        if mode:
            write_json(OUT / "prediction_load.json", metrics)
