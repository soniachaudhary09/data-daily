"""Where scores are kept.

On your laptop: a file called scores.db.
Online: a Postgres database (such as Neon). Its address is a secret called DATABASE_URL.
"""
import os
import sqlite3
from pathlib import Path
from urllib.parse import urlparse

import streamlit as st

ROOT = Path(__file__).parent.parent
DB_FILE = ROOT / "scores.db"

TABLES = [
    "CREATE TABLE IF NOT EXISTS people (name_key TEXT PRIMARY KEY, name TEXT, pin TEXT, hidden INTEGER, joined TEXT)",
    "CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, name_key TEXT, expires BIGINT)",
    "CREATE TABLE IF NOT EXISTS guards (key TEXT PRIMARY KEY, fails INTEGER, locked_until BIGINT)",
    "CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)",
    "CREATE TABLE IF NOT EXISTS attempts ({id}name TEXT, day TEXT, question_id TEXT, topic TEXT, correct INTEGER)",
    "CREATE TABLE IF NOT EXISTS game_scores ({id}name TEXT, day TEXT, game TEXT, score INTEGER, out_of INTEGER, won INTEGER)",
    "CREATE TABLE IF NOT EXISTS mock_interviews ({id}name TEXT, day TEXT, answers INTEGER, average REAL)",
    "CREATE INDEX IF NOT EXISTS attempts_name ON attempts (name)",
    "CREATE INDEX IF NOT EXISTS game_scores_name ON game_scores (name)",
    "CREATE INDEX IF NOT EXISTS mock_interviews_name ON mock_interviews (name)",
]


class DatabaseDown(Exception):
    """The online database can't be reached."""


def secret(name):
    """Secrets live in Streamlit's private settings online, never in the code."""
    try:
        value = st.secrets.get(name, "")
    except Exception:  # there is no secrets file, which is normal on a laptop
        value = ""
    return str(value or os.environ.get(name, "")).strip()


def online():
    return bool(secret("DATABASE_URL"))


def needs_setup():
    """True on Streamlit Cloud without a database. Everyone would share one file there, so the app must not start."""
    host = urlparse(st.context.url or "").hostname or ""
    return not online() and (str(ROOT).startswith("/mount/src") or host.endswith(".streamlit.app"))


def oldest_first():
    return "id" if online() else "rowid"


@st.cache_resource(show_spinner=False)
def _pool(address):
    from psycopg_pool import ConnectionPool

    # min_size=0 lets the free database go to sleep when nobody is using the app
    pool = ConnectionPool(address, min_size=0, max_size=5, max_idle=120, timeout=25, open=True, check=ConnectionPool.check_connection,
                          kwargs={"autocommit": True, "prepare_threshold": None, "connect_timeout": 20})
    with pool.connection() as db:
        for table in TABLES:
            db.execute(table.format(id="id BIGSERIAL PRIMARY KEY, "))
    return pool


def run(sql, values=()):
    """Runs one command and returns its rows. Always pass values separately, never inside the text."""
    if online():
        import psycopg

        try:
            with _pool(secret("DATABASE_URL")).connection() as db:
                cursor = db.execute(sql.replace("?", "%s"), values)
                return cursor.fetchall() if cursor.description else []
        except psycopg.OperationalError as problem:
            raise DatabaseDown() from problem
    db = sqlite3.connect(DB_FILE, timeout=20)
    try:
        for table in TABLES:
            db.execute(table.format(id=""))
        rows = db.execute(sql, values).fetchall()
        db.commit()
        return rows
    finally:
        db.close()
