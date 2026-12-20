"""Session-local dashboard cache behavior without live account writes."""

import pandas as pd
import pytest

from services.phase2 import accounts, metrics


def test_snapshot_reuse_and_expiry(monkeypatch):
    calls = []
    clock = [0]
    monkeypatch.setattr(metrics, "monotonic", lambda: clock[0])

    def load(filters):
        calls.append(filters)
        return {"Overall": pd.DataFrame({"reviews": [len(calls)]})}

    monkeypatch.setattr(metrics, "summary", load)
    session = {}
    filters = {"rating": 4, "platform": "Amazon"}
    first = metrics.cached(session, filters)["Overall"]
    first.iat[0, 0] = -1
    assert first.iat[0, 0] == -1
    metrics.cached(session, {"rating": 5})
    clock[0] = 89
    assert metrics.cached(session, dict(reversed(filters.items())))["Overall"].iat[0, 0] == 1
    assert metrics.cached({}, filters)["Overall"].iat[0, 0] == 3
    clock[0] = 90
    assert metrics.cached(session, filters)["Overall"].iat[0, 0] == 4
    for rating in range(1, 6):
        metrics.cached(session, {"rating": rating})
    assert len(session["_snapshots"]) == 3
    metrics.clear_session_cache(session)
    assert not session


def test_search_scope_and_logout(monkeypatch):
    calls = []
    clock = [0]
    monkeypatch.setattr(metrics, "monotonic", lambda: clock[0])

    def lookup(term, platform):
        calls.append((term, platform))
        return [term]

    monkeypatch.setattr(metrics, "lookup", lookup)
    state = {}
    metrics.cached_lookup(state, " abc ", "Amazon").clear()
    assert metrics.cached_lookup(state, "abc", "Amazon") == ["abc"]
    metrics.cached_lookup(state, "abc", "Flipkart")
    metrics.cached_lookup({}, "abc", "Amazon")
    assert len(calls) == 3
    clock[0] = 90
    metrics.cached_lookup(state, "abc", "Amazon")
    assert len(calls) == 4
    for i in range(12):
        metrics.cached_lookup(state, str(i))
    assert len(state["_product_searches"]) == 8
    accounts.establish(state)
    assert not state


def test_errors_are_not_cached(monkeypatch):
    state = {}
    def unavailable(*args):
        raise RuntimeError

    monkeypatch.setattr(metrics, "lookup", unavailable)
    with pytest.raises(RuntimeError):
        metrics.cached_lookup(state, "abc")
    monkeypatch.setattr(metrics, "lookup", lambda *_: [])
    assert metrics.cached_lookup(state, "abc") == []


def test_one_options_read(monkeypatch):
    calls = []
    def query(sql):
        calls.append(sql)
        return [{"kind": "issue", "v": "Example"}]

    monkeypatch.setattr(metrics.database, "query", query)
    assert metrics.options() == {"category": [], "brand": [], "issue": ["Example"]}
    assert len(calls) == 1


@pytest.mark.parametrize("elapsed,expected_reads", [(1800, 0), (60, 1)])
def test_expired_or_revoked_account_clears_private_state(monkeypatch, elapsed, expected_reads):
    state = {"_identity": (1, 2, 0), "_brief": object(), "_snapshots": {}, "chat": ["fixture"]}
    reads = []
    monkeypatch.setattr(accounts, "monotonic", lambda: elapsed)

    def revoked(statement, args):
        assert "user_id=:uid" in statement and "updated_at=:version" in statement
        reads.append(args)
        return []

    monkeypatch.setattr(accounts.database, "query", revoked)
    assert accounts.current(state) is None
    assert len(reads) == expected_reads
    assert state == {}


def test_product_term_is_bound_and_scoped(monkeypatch):
    term = "sample's item"

    def read(statement, args):
        assert term not in statement and ":term" in statement
        assert args["term"] == term and args["platform"] == "Flipkart"
        assert not args["any_platform"]
        return []

    monkeypatch.setattr(metrics.database, "query", read)
    assert metrics.lookup(term, "Flipkart") == []
