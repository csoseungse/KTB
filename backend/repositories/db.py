import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi import Request

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "backend/data/ktb.sqlite3"


def initialize(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db:
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if path == DEFAULT_DB and 0 < version < 4:
            backup = path.with_name("before-accounts.sqlite3" if version<3 else "before-operations.sqlite3")
            if not backup.exists():
                with closing(sqlite3.connect(backup)) as target:
                    db.backup(target)
        for sql in sorted((ROOT / "db/migrations").glob("[0-9]*_*.sql")):
            if int(sql.name.split("_")[0]) <= version:
                continue
            db.executescript("BEGIN;\n" + sql.read_text(encoding="utf-8-sig") + "\nCOMMIT;")


def connection(request: Request):
    with closing(sqlite3.connect(request.app.state.db_path, check_same_thread=False)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            yield db
