"""Bounded panel history shared by gateway workers and local demo processes."""
import json
import logging
import os
import sqlite3
from collections import deque
from contextlib import contextmanager, closing
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

logger = logging.getLogger(__name__)
_fallback = deque(maxlen=200)
_lock = Lock()


@contextmanager
def local_database(filename: str):
    root = Path(os.environ.get("RAJYA_STATE_DIR") or Path(__file__).resolve().parents[1] / ".rajya-data")
    root.mkdir(mode=0o777 if os.name == "nt" else 0o700, parents=True, exist_ok=True)
    with closing(sqlite3.connect(root / filename, timeout=5)) as db, db:
        yield db


def _init(db):
    db.execute("""CREATE TABLE IF NOT EXISTS traces (
        id INTEGER PRIMARY KEY, offline INTEGER NOT NULL, body TEXT NOT NULL
    )""")


def record_canonical_state(state: dict):
    offline = os.getenv("RAJYA_OFFLINE_DEMO") == "1"
    mode = "OFFLINE_DEMO" if offline else "GATEWAY"
    if os.getenv("RAJYA_LIVE_BUCKET_DEMO") == "1":
        mode = "SIMULATED_CORE_LIVE_BUCKET"
    entry = {**state, "run_mode": mode,
             "recorded_at": datetime.now(timezone.utc).isoformat()}
    try:
        with local_database("panel.sqlite3") as db:
            _init(db)
            db.execute("INSERT INTO traces (offline, body) VALUES (?, ?)", (offline, json.dumps(entry)))
            db.execute("DELETE FROM traces WHERE id <= (SELECT MAX(id) FROM traces) - 200")
    except (OSError, sqlite3.Error, TypeError, ValueError):
        logger.exception("Cannot persist panel history. Using worker memory for this trace.")
        with _lock:
            _fallback.appendleft(entry)


def get_recent_traces(limit: int = 50, include_offline: bool = False) -> list[dict]:
    with _lock:
        entries = [t for t in _fallback if include_offline or t["run_mode"] != "OFFLINE_DEMO"]
    try:
        with local_database("panel.sqlite3") as db:
            _init(db)
            from app.bucket_outbox import init, refresh
            from app.flow_outbox import refresh as refresh_flow
            init(db)
            rows = db.execute("SELECT body FROM traces WHERE offline = 0 OR ? ORDER BY id DESC LIMIT ?",
                              (include_offline, limit))
            for row in rows:
                entry = json.loads(row[0])
                refresh(db, entry)
                refresh_flow(db, entry)
                entries.append(entry)
    except (OSError, sqlite3.Error, ValueError):
        logger.warning("Shared panel history unavailable", exc_info=True)
    return sorted(entries, key=lambda t: t["recorded_at"], reverse=True)[:limit]
