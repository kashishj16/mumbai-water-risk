"""
db.py — SQLite access for the dashboard API.

Design note: this project's entire dataset is small by construction (8 audited
cut events, ~200 time-series points total — see README "Statistical honesty").
There is no pooling, ORM, or caching layer here because none of that is
warranted at this scale; a single short-lived connection per request is the
honest choice for data this size, not a shortcut.
"""
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "mumbai_water.db"
SQL_DIR = ROOT / "sql"


def ensure_db():
    """Build mumbai_water.db from data/processed/*.csv if it doesn't exist yet."""
    if DB_PATH.exists():
        return
    import subprocess
    import sys
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "06_build_db.py")],
        check=True, cwd=str(ROOT),
    )


def get_connection():
    ensure_db()
    con = sqlite3.connect(str(DB_PATH))
    con.row_factory = sqlite3.Row
    return con


def query(sql, params=()):
    """Run a SELECT and return a list of plain dicts."""
    con = get_connection()
    try:
        cur = con.execute(sql, params)
        rows = [dict(r) for r in cur.fetchall()]
        return rows
    finally:
        con.close()


def query_sql_file(filename, params=()):
    """Run one of the project's own sql/*.sql files verbatim, unmodified."""
    text = (SQL_DIR / filename).read_text(encoding="utf-8")
    return query(text, params)
