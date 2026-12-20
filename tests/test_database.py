"""Offline checks. No real credentials or database connections."""

import json
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import SQLAlchemyError

import config
import database
from scripts import verify_database as verifier
from services.exceptions import ConfigurationError, DatabaseError


@pytest.fixture
def settings(monkeypatch):
    database.close_pool()
    monkeypatch.setattr(config, "BASE_DIR", config.BASE_DIR / "tests/nonexistent-fixture")
    for key, value in dict(HOST="localhost", PORT="5432", NAME=config.DATABASE_NAME,
                           USER="fixture", PASSWORD="test" + "@:/?#").items():
        monkeypatch.setenv("DB_" + key, value)
    yield
    database.close_pool()


@pytest.mark.parametrize("key", ["HOST", "PORT", "NAME", "USER", "PASSWORD"])
def test_missing(settings, monkeypatch, key):
    monkeypatch.delenv("DB_" + key)
    with pytest.raises(ConfigurationError):
        database.get_engine()


@pytest.mark.parametrize("key,value", [("PORT", "n/a"), ("PORT", "-1"), ("PORT", "65536"),
                                        ("PORT", "0"), ("NAME", "postgres"), ("HOST", "remote")])
def test_bad_target(settings, monkeypatch, key, value):
    monkeypatch.setenv("DB_" + key, value)
    with pytest.raises(ConfigurationError):
        config.database_settings()


def test_pool_lazy_and_safe_url(settings):
    engine = database.get_engine()
    assert engine is database.get_engine()
    assert engine.pool.checkedout() == engine.pool.checkedin() == 0
    assert engine.url.drivername == "postgresql+psycopg"
    assert engine.url.password == config.database_settings()["password"]
    assert engine.url.password not in repr(engine)
    assert engine.hide_parameters and engine.pool.size() == 5


@pytest.fixture
def pool(monkeypatch):
    engine = MagicMock()
    conn = engine.connect.return_value.__enter__.return_value
    conn.exec_driver_sql.return_value.scalar_one.return_value = "on"
    monkeypatch.setattr(database, "get_engine", lambda: engine)
    return engine, conn


def test_parameterization_and_cleanup(pool):
    engine, conn = pool
    database.query("SELECT :value", {"value": "O'Brien"})
    statement, values = conn.execute.call_args.args
    assert str(statement) == "SELECT :value"
    assert values == {"value": "O'Brien"}
    assert "READ ONLY" in conn.exec_driver_sql.call_args_list[0].args[0]
    conn.rollback.assert_called_once()
    engine.connect.return_value.__exit__.assert_called_once()


def test_fail_closed(pool):
    _, conn = pool
    conn.exec_driver_sql.return_value.scalar_one.return_value = "off"
    with pytest.raises(DatabaseError):
        database.query("SELECT 1")
    conn.execute.assert_not_called()
    conn.rollback.assert_called_once()


@pytest.mark.parametrize("phase", ["connect", "execute"])
def test_sanitized_failure(pool, phase, monkeypatch):
    engine, conn = pool
    logger = MagicMock()
    monkeypatch.setattr(database, "get_logger", lambda name: logger)
    operation = engine.connect if phase == "connect" else conn.execute
    marker = "private-fixture-marker"
    operation.side_effect = SQLAlchemyError(marker)
    with pytest.raises(DatabaseError) as error:
        database.query("SELECT 1")
    logger.error.assert_called_once()
    assert marker not in str(error.value) + str(logger.mock_calls)
    if phase == "execute":
        conn.rollback.assert_called_once()
        engine.connect.return_value.__exit__.assert_called_once()


def test_caller_exception(pool):
    engine, conn = pool
    with pytest.raises(RuntimeError):
        with database.read_connection():
            raise RuntimeError()
    conn.rollback.assert_called_once()
    engine.connect.return_value.__exit__.assert_called_once()


@pytest.mark.parametrize("section", verifier.CATALOG)
def test_schema_drift(section):
    contract = json.loads(verifier.CONTRACT.read_text())
    live = dict(contract, **{section: contract[section][1:]})
    assert verifier.compare(live, contract) == [section]


def test_reviewed_contract():
    contract = json.loads(verifier.CONTRACT.read_text())
    assert verifier.sql_hashes() == contract["sql_sha256"]
    assert [len(contract[k]) for k in verifier.CATALOG] == [12, 70, 117, 28]
    assert sum(not idx[2] for idx in contract["indexes"]) == 10
    assert sum(c[1] == "f" for c in contract["constraints"]) == 11
    assert sum(c[1] == "p" for c in contract["constraints"]) == 12
    assert all(c[3] and c[4] for c in contract["constraints"] + contract["indexes"])
    assert any("rating >= 4" in c[2] and "Positive" in c[2] for c in contract["constraints"])
    assert any(c[2] == "PRIMARY KEY (review_id)" for c in contract["constraints"])
    assert any(c[2] == "brand_id" and c[0] == "products" and not c[4] for c in contract["columns"])


def test_reference_values():
    from services.etl.etl_config import load_etl_config
    values = verifier.expected_references()
    assert values["platforms"] == ["Amazon", "Flipkart"]
    assert values["categories"] == sorted(load_etl_config()["supported_categories"])
    assert len(set(values["complaint_categories"])) == 10
