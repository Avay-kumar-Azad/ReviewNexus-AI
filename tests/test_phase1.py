"""Synthetic local tests. All database writes are simulated."""
from unittest.mock import MagicMock

import joblib
import numpy as np
import pandas as pd
import pytest

from services.phase1 import loading, analytics, complaints, nlp, training


def test_dimension_identity_and_conflicts():
    rows = [(1,"abc","name"), (2,"abc",None)]
    assert len(loading.unique(rows+rows, 2)) == 2
    with pytest.raises(ValueError):
        loading.unique(rows+[(1,"abc","different")],2)


def test_nullable_types():
    frame = pd.DataFrame({"x":[pd.NA],"when":[pd.Timestamp("2024-01-01")],"text":["NA"]})
    row = next(loading.tuples(frame))
    assert row[0] is None and row[1].isoformat()=="2024-01-01" and row[2]=="NA"


@pytest.mark.parametrize("existing", [[("a",2)], [("b",1)], [("a",1),("a",1)]])
def test_unexpected_existing(existing):
    with pytest.raises(ValueError):
        loading.pending({("a",):("a",1)},existing,1,"fixture")


@pytest.mark.parametrize("apply,exists", [(False,False),(True,True)])
def test_no_write_for_dry_run_or_rerun(apply, exists):
    conn = MagicMock()
    rows = [("test",)]
    conn.execute.return_value = rows if exists else []
    result = {}
    loading.sync(conn,"brands",rows,1,apply,result)
    conn.cursor.assert_not_called()
    assert result["brands"]["pending_before"] == int(not exists)


def test_rollback_delegated_on_error(monkeypatch):
    mock = MagicMock()
    conn = mock.return_value.__enter__.return_value
    conn.execute.return_value.fetchone.side_effect = [("reviewnexus_db","off"),(True,)]
    monkeypatch.setattr(loading.psycopg,"connect",mock)
    monkeypatch.setattr(loading,"database_settings",lambda: dict(database="reviewnexus_db",username="fixture"))
    with pytest.raises(ValueError):
        with loading.transaction(True):
            raise ValueError("synthetic")
    assert mock.return_value.__exit__.call_args.args[0] is ValueError


def test_orphan_detection():
    src = {("r",):("r","p")}
    assert loading.pending(src,[],1,"reviews") == [("r","p")]
    with pytest.raises(ValueError):
        loading.pending(src,[("r","other")],1,"reviews")


def test_analytical_catalogue():
    entries = analytics.catalogue()
    assert len(entries)>=50
    assert all(k==f"Q{i:02}" for i,k in enumerate(entries,1))
    assert all(len(e)==5 and e[-1].count(";")==1 for e in entries.values())
    assert "rating>=4" in entries["Q01"][-1]
    assert "hits>0" in entries["Q41"][-1]
    assert "review_date IS NOT NULL" in entries["Q48"][-1]


@pytest.fixture
def model_dir():
    from uuid import uuid4

    path = loading.OUT / uuid4().hex
    path.mkdir()
    yield path
    for name in ("fixture.joblib", "fixture.json"):
        (path/name).unlink(missing_ok=True)
    path.rmdir()


def test_model_metrics_and_persistence(model_dir):
    texts = np.array(["bad poor","good nice","average fair"]*12)
    labels = np.array(["Negative","Positive","Neutral"]*12)
    parts = {"train":np.arange(24),"validation":np.arange(24,30),"test":np.arange(30,36)}
    name, model, report = training.train_models(texts, labels, parts)
    assert len(report)==3 and report[name]["macro avg"]["f1-score"]==1
    path = model_dir/"fixture.joblib"
    joblib.dump(model,path)
    loading.write_json(path.with_suffix(".json"),{"sha256":nlp.calculate_checksum(path)})
    assert nlp.predict(["bad poor"],nlp.load_model(path))==["Negative"]
    path.write_bytes(b"altered")
    with pytest.raises(ValueError):
        nlp.load_model(path)


@pytest.mark.parametrize("v",[None, "", "  ",np.nan])
def test_missing_text(v):
    with pytest.raises(ValueError):
        nlp.tokenize(v)


def test_negation_unicode_and_grouping():
    assert nlp.tokenize("NOT good 😞!")==["not","good","😞","!"]
    assert "न" in nlp.normalize("नहीं")
    g=nlp.groups(["nice green blue white","Nice green blue white!","nice green blue white black","unrelated"])
    assert g[0]==g[1]==g[2] and g[2]!=g[3]


@pytest.mark.parametrize("phrase,topic",[
    ("flimsy build","Product quality"), ("battery drains fast","Battery"),
    ("screen is terrible","Display"), ("blurry camera","Camera"),
    ("late delivery","Delivery delays"), ("damaged box","Packaging damage"),
    ("overpriced","Pricing"), ("stopped working","Product defects"),
    ("customer service was rude","Customer service"), ("refund denied","Refund and replacement")])
def test_topics(phrase,topic):
    assert topic in complaints.detect(phrase)


@pytest.mark.parametrize("phrase",["battery is good","no problems with battery","display is not bad",
                                   "no delays","not defective","not overpriced","very unhappy","great camera"])
def test_clean(phrase):
    assert not complaints.detect(phrase)


def test_multilabel():
    assert set(complaints.detect("late delivery but camera is poor"))=={"Delivery delays","Camera"}
