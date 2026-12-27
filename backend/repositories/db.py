import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi import Request

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "backend/data/ktb.sqlite3"


def initialize(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db:
        if db.execute("PRAGMA user_version").fetchone()[0] == 0:
            sql = ROOT / "db/migrations/001_initial.sql"
            db.executescript("BEGIN;\n" + sql.read_text(encoding="utf-8-sig") + "\nCOMMIT;")


def connection(request: Request):
    with closing(sqlite3.connect(request.app.state.db_path, check_same_thread=False)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            yield db
