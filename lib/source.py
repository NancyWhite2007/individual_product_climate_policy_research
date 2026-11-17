import os
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT.parent
LIBRARY = (
    COURSE
    / "气候金融项目（research）"
    / "政策文本库"
    / "data"
    / "library.sqlite"
)
BUNDLED = ROOT / "corpus" / "library.sqlite"
LOCAL = ROOT / "data" / "local_notes.sqlite"


def resolve_db():
    override = os.environ.get("POLICY_LIBRARY_DB")
    if override:
        return Path(override)
    if LIBRARY.exists():
        return LIBRARY
    return BUNDLED


DB_PATH = resolve_db()
BACKUPS = ROOT / "data" / "backups"


def connect():
    if not DB_PATH.exists():
        raise FileNotFoundError(DB_PATH)
    return sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)


def rows(con, sql, params=()):
    con.row_factory = sqlite3.Row
    return [dict(row) for row in con.execute(sql, params)]


def local_connect():
    LOCAL.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(LOCAL)
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS condition_rows (
            row_id INTEGER PRIMARY KEY AUTOINCREMENT,
            indicator_name TEXT,
            unit TEXT,
            region TEXT,
            year TEXT,
            source TEXT,
            definition TEXT,
            value_text TEXT,
            imported_at TEXT
        )
        """
    )
    con.commit()
    return con
