"""Lazy local PostgreSQL pool. Only trusted, parameterized read queries belong here."""

from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import URL, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from config import database_settings
from services.exceptions import DatabaseError
from services.logger_service import get_logger


@lru_cache(maxsize=1)
def get_engine():
    settings = database_settings()
    try:
        return create_engine(
            URL.create("postgresql+psycopg", **settings),
            connect_args={"connect_timeout": 20, "application_name": "ReviewNexusAI",
                          "options": "-c default_transaction_read_only=on -c statement_timeout=15000"},
            pool_size=5, max_overflow=3, pool_timeout=5, pool_recycle=1800,
            pool_pre_ping=True, hide_parameters=True, echo=False,
        )
    except (SQLAlchemyError, ValueError, ImportError, OSError):
        get_logger("Database").error("PostgreSQL engine initialization failed.")
        raise DatabaseError() from None


def close_pool():
    """Dispose idle connections at shutdown, after all callers have returned."""
    if get_engine.cache_info().currsize:
        get_engine().dispose()
        get_engine.cache_clear()


@contextmanager
def read_connection():
    """Use a consistent snapshot and always roll back before returning to the pool."""
    try:
        with get_engine().connect() as conn:
            try:
                conn.exec_driver_sql("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                if conn.exec_driver_sql("SHOW transaction_read_only").scalar_one() != "on":
                    raise DatabaseError("Read-only transaction required.")
                yield conn
            finally:
                conn.rollback()
    except (SQLAlchemyError, OSError):
        get_logger("Database").error("PostgreSQL read failed. Check local configuration and service.")
        raise DatabaseError() from None


def query(statement, parameters=None):
    """Use SQLAlchemy :name binds for values. Never accept SQL from the UI."""
    with read_connection() as conn:
        return conn.execute(text(statement), parameters or {}).mappings().all()


def health():
    row = query("SELECT current_database() AS database, current_setting('server_version') AS version, "
                "current_setting('server_encoding') AS encoding, "
                "current_setting('transaction_read_only') AS read_only")[0]
    return dict(row)
