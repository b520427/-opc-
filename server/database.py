"""SQLite WAL connection helper and audit logging."""
from __future__ import annotations

import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from . import config

_ACTIVE_DB_PATH: Path = config.DB_PATH


def set_db_path(path: Path) -> None:
    global _ACTIVE_DB_PATH
    _ACTIVE_DB_PATH = path


def get_db_path() -> Path:
    return _ACTIVE_DB_PATH


def now_ms() -> int:
    return int(time.time() * 1000)


def connect() -> sqlite3.Connection:
    _ACTIVE_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(_ACTIVE_DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    return conn


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | None = None) -> None:
    if db_path is not None:
        set_db_path(db_path)
    schema_sql = (config.SERVER_DIR / "schema.sql").read_text("utf-8")
    with get_conn() as conn:
        conn.executescript(schema_sql)


def record_audit(
    conn: sqlite3.Connection,
    actor_id: str,
    action: str,
    target_type: str,
    target_id: str,
    detail: dict[str, Any] | None = None,
) -> None:
    conn.execute(
        """
        INSERT INTO audit_logs (actor_id, action, target_type, target_id, detail_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (actor_id, action, target_type, target_id, json.dumps(detail or {}, ensure_ascii=False), now_ms()),
    )
