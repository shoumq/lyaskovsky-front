import os
from functools import lru_cache
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, date
from zoneinfo import ZoneInfo
from sqlalchemy import create_engine, event, text


def local():
    return os.getenv("ENVIRONMENT") in ("development", "test")


def today(tz):
    fixed = os.getenv("CABINET_DEMO_DATE")
    return (
        date.fromisoformat(fixed)
        if fixed and local()
        else datetime.now(ZoneInfo(tz)).date()
    )


@lru_cache
def connect_engine(path):
    path.parent.mkdir(mode=0o700, exist_ok=True, parents=True)
    engine = create_engine(
        "sqlite:///" + str(path),
        connect_args={"check_same_thread": False, "timeout": 10},
    )

    @event.listens_for(engine, "connect")
    def configure(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA journal_mode=WAL")

    return engine


def engine():
    return connect_engine(
        Path(os.getenv("CABINET_DB", "state/cabinet.sqlite3")).resolve()
    )


@contextmanager
def transaction(write=False):
    with engine().begin() as c:
        c.exec_driver_sql("BEGIN IMMEDIATE" if write else "BEGIN")
        yield c


def rows(c, sql, **params):
    return [dict(row) for row in c.execute(text(sql), params).mappings()]


def one(c, sql, **params):
    return next(iter(rows(c, sql, **params)), None)


def put(c, table, **fields):
    # Table and column names come exclusively from code.
    names = list(fields)
    stmt = f"INSERT INTO {table} ({','.join(names)}) VALUES ({','.join(':' + n for n in names)})"
    return c.execute(text(stmt), fields).lastrowid


def change(c, sql, **params):
    return c.execute(text(sql), params).rowcount
