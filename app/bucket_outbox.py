"""Durable delivery of Bucket artifacts, independent of Core execution."""
import json
import logging
import os
import random
import threading
import time
from contextlib import asynccontextmanager
from uuid import uuid4

from app.niyantran_streamer import local_database

log = logging.getLogger(__name__)


def init(db):
    db.execute("""CREATE TABLE IF NOT EXISTS deliveries (
        id TEXT PRIMARY KEY, target TEXT NOT NULL, body TEXT,
        stage TEXT NOT NULL, due REAL NOT NULL, attempts INTEGER NOT NULL,
        error TEXT, receipt TEXT, lease TEXT
    )""")


def worker_ready(target):
    """Only hand off when a worker sharing this database serves this Bucket."""
    with local_database("panel.sqlite3") as db:
        init(db)
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='bucket_workers'").fetchone():
            return False
        now = time.time()
        return bool(db.execute("""SELECT 1 FROM bucket_workers WHERE target=? AND
            (seen>? OR EXISTS (SELECT 1 FROM deliveries WHERE target=? AND lease IS NOT NULL AND due>?))""",
            (target, now-12, target, now)).fetchone())


def enqueue(artifact, target, *, background=False):
    """Save before the first network operation. Never change destination or UUID."""
    with local_database("panel.sqlite3") as db:
        init(db)
        db.execute("""INSERT OR IGNORE INTO deliveries
                   (id,target,body,stage,due,attempts) VALUES (?,?,?,?,?,0)""",
                   (artifact["artifact_id"], target, json.dumps(artifact),
                    "append", time.time() + (0 if background else 30)))


def claim(target, artifact_id=None):
    with local_database("panel.sqlite3") as db:
        init(db)
        db.execute("BEGIN IMMEDIATE")
        now = time.time()
        row = db.execute("""SELECT id,body,stage,attempts,receipt FROM deliveries
            WHERE target=? AND (due<=? OR (attempts=0 AND id=?)) AND stage NOT IN ('stored','blocked')
            AND (? IS NULL OR id=?) ORDER BY due LIMIT 1""",
            (target, now, artifact_id, artifact_id, artifact_id)).fetchone()
        if not row:
            return None
        token = uuid4().hex
        db.execute("UPDATE deliveries SET lease=?,due=?,attempts=attempts+1 WHERE id=?",
                   (token, now+300, row[0]))
        return dict(id=row[0], artifact=json.loads(row[1]), stage=row[2], attempts=row[3]+1,
                    receipt=json.loads(row[4]) if row[4] else {}, lease=token, target=target)


def save(job, stage, *, error=None, delay=None):
    """Checkpoint before POST. A crashed sender must reconcile by ID before writing."""
    terminal = stage in ("stored", "blocked")
    lease = job["lease"] if delay is None and not terminal else None
    with local_database("panel.sqlite3") as db:
        changed = db.execute("""UPDATE deliveries SET body=?,stage=?,due=?,error=CASE WHEN ? THEN error ELSE ? END,receipt=?,lease=?
            WHERE id=? AND lease=?""",
            (None if stage == "stored" else json.dumps(job["artifact"]), stage,
             time.time() + (300 if lease else delay or 0), bool(lease), error, json.dumps(job["receipt"]),
             lease, job["id"], job["lease"]))
        if not changed.rowcount:
            raise RuntimeError("Bucket delivery lease lost")
        if stage == "stored" and db.execute(
                "SELECT 1 FROM sqlite_master WHERE name='traces'").fetchone():
            # Keep the receipt while its panel row exists, including late recovery.
            db.execute("""DELETE FROM deliveries WHERE stage='stored' AND due<?
                          AND id NOT IN (SELECT json_extract(body,'$.bucket_delivery_id') FROM traces
                          WHERE json_extract(body,'$.bucket_delivery_id') IS NOT NULL)""",
                       (time.time()-7*86400,))
    job["stage"] = stage


def defer(job, error, *, blocked=False, conflict=False):
    # A moving chain is healthy. Spread contenders out without applying the
    # long outage backoff to a definite parent rejection.
    if conflict:
        delay = random.uniform(3, min(50, 5 * job["attempts"] + 5))
    else:
        delay = min(900, 15 * 2**min(job["attempts"], 6)) + random.uniform(0, 10)
    save(job, "blocked" if blocked else job["stage"], error=error, delay=delay)
    log.warning("Bucket %s %s: %s", job["id"], job["stage"], error)


def refresh(db, entry):
    key = entry.get("bucket_delivery_id")
    if not key or entry.get("bucket_status") == "STORED":
        return
    row = db.execute("SELECT stage,attempts,error,receipt,due,lease FROM deliveries WHERE id=?", (key,)).fetchone()
    if not row:
        return
    stage, attempts, error, receipt, due, lease = row
    active = bool(lease and due > time.time())
    entry.update(bucket_delivery_stage=stage, bucket_attempts=attempts, bucket_error=error,
                 bucket_active=active,
                 bucket_retry_at=due if not active and stage not in ("stored", "blocked") else None)
    if stage == "blocked":
        entry["bucket_status"] = "UNCONFIRMED"
    if stage == "stored":
        meta = json.loads(receipt)
        entry.update(bucket_status="STORED", bucket_persistence=True,
                     bucket_artifact_id=meta["artifact_id"], bucket_hash=meta.get("hash"),
                     bucket_parent_hash=meta.get("parent_hash"))


def worker(stop):
    from app.layer5_bucket import BUCKET_SERVICE_URL, process_pending
    while not stop.is_set():
        try:
            with local_database("panel.sqlite3") as db:
                db.execute("CREATE TABLE IF NOT EXISTS bucket_workers (target TEXT PRIMARY KEY, seen REAL)")
                db.execute("INSERT OR REPLACE INTO bucket_workers VALUES (?,?)", (BUCKET_SERVICE_URL, time.time()))
            process_pending()
        except Exception:
            log.exception("Bucket retry worker will resume on the next poll")
        stop.wait(2)


@asynccontextmanager
async def lifespan(app):
    stop = threading.Event()
    if os.getenv("BUCKET_RETRY_WORKER", "1") != "0":
        threading.Thread(target=worker, args=(stop,), daemon=True, name="bucket-delivery").start()
    if os.getenv("INSIGHTFLOW_WORKER", "1") != "0":
        from app.flow_outbox import worker as flow_worker
        threading.Thread(target=flow_worker, args=(stop,), daemon=True, name="flow-delivery").start()
    try:
        yield
    finally:
        stop.set()
