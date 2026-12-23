"""Persist InsightFlow events and verify receipts without replaying Core."""
import json
import logging
import os
import random
import sqlite3
import threading
import time
from datetime import datetime, timezone
from uuid import uuid4

from app import insight_client as flow
from app.niyantran_streamer import local_database

log = logging.getLogger(__name__)
running = threading.Event()


def _init(db):
    db.execute("""CREATE TABLE IF NOT EXISTS flow_jobs (
        id TEXT PRIMARY KEY, destination TEXT NOT NULL, event TEXT NOT NULL,
        state TEXT NOT NULL, due REAL, lease TEXT, rounds INTEGER DEFAULT 0,
        audit TEXT, confirmed REAL, verified REAL, created REAL NOT NULL
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS flow_due ON flow_jobs(destination, due)")


def submit(event, config):
    key = str(uuid4())
    target = flow.endpoints(config)["flow"]
    now = time.time()
    background = running.is_set()
    with local_database("panel.sqlite3") as db:
        _init(db)
        db.execute("""INSERT INTO flow_jobs(id,destination,event,state,due,created)
                      VALUES(?,?,?,'PENDING',?,?)""",
                   (key, target, json.dumps(event), now if background else now + 60, now))
    if background:
        return flow.FlowReceipt("PENDING", delivery_id=key)
    return process_once(key, config) or flow.FlowReceipt("PENDING", delivery_id=key)


def process_once(key=None, config=None):
    config = config or flow.settings()
    if os.getenv("RAJYA_OFFLINE_DEMO") == "1" or flow.configuration_problem(config):
        return
    urls = flow.endpoints(config)
    now, lease = time.time(), uuid4().hex
    with local_database("panel.sqlite3") as db:
        _init(db)
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("""SELECT id,event,rounds,audit FROM flow_jobs
            WHERE destination=? AND due IS NOT NULL AND
              ((? IS NULL AND due<=?) OR (id=? AND rounds=0))
            ORDER BY due LIMIT 1""", (urls["flow"], key, now, key)).fetchone()
        if not row:
            return
        key, raw, rounds, audit = row
        db.execute("UPDATE flow_jobs SET due=?,lease=?,rounds=rounds+1 WHERE id=?",
                   (now + 120, lease, key))
    event = json.loads(raw)
    verified = confirmed = None
    later = None
    if audit:
        # A confirmed POST must never be repeated because a lookup failed.
        try:
            ok = flow._verify_audit(urls["lookup"], event, audit,
                                    {"X-Insight-Token": config["INSIGHTFLOW_TOKEN"]})
        except (OSError, ValueError, TypeError):
            ok = False
        state = "SENT"
        if ok:
            verified = time.time()
        else:
            later = True
    else:
        receipt = flow.deliver(event, config)
        state, audit = receipt.status, receipt.audit_id
        if state == "SENT":
            confirmed = time.time()
        elif state == "UNCONFIRMED":
            later = True
    due = None
    if confirmed:
        due = confirmed
    elif later and rounds < 7:
        due = time.time() + min(900, 15 * 2**rounds) + random.uniform(0, 5)
    with local_database("panel.sqlite3") as db:
        changed = db.execute("""UPDATE flow_jobs SET state=?,audit=?,due=?,lease=NULL,
            confirmed=COALESCE(confirmed,?),verified=? WHERE id=? AND lease=?""",
            (state, audit, due, confirmed, verified, key, lease))
        if not changed.rowcount:
            return
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='traces'").fetchone():
            db.execute("""DELETE FROM flow_jobs WHERE due IS NULL AND created<?
                       AND id NOT IN (SELECT json_extract(body,'$.insightflow_delivery_id') FROM traces
                       WHERE json_extract(body,'$.insightflow_delivery_id') IS NOT NULL)""",
                       (time.time()-30*86400,))
    return flow.FlowReceipt(state, audit, key)


def refresh(db, entry):
    key = entry.get("insightflow_delivery_id")
    if not key:
        return
    row = db.execute("""SELECT state,event,audit,confirmed,verified,rounds,due,created
                        FROM flow_jobs WHERE id=?""", (key,)).fetchone()
    if not row:
        return
    state, raw, audit, confirmed, verified, rounds, due, created = row
    event = json.loads(raw)
    entry.update(insightflow_status=state, insightflow_audit_id=audit,
                 insightflow_submitted_at=event["timestamp"], insightflow_rounds=rounds,
                 insightflow_retry_pending=due is not None)
    if confirmed:
        entry["insightflow_confirmed_at"] = datetime.fromtimestamp(confirmed, timezone.utc).isoformat()
        entry["insightflow_latency_ms"] = max(0, round((confirmed-created)*1000))
        entry["insightflow_lookup"] = "VERIFIED" if verified else ("PENDING" if due else "UNCONFIRMED")
    if verified:
        entry["insightflow_event"] = event


def worker(stop):
    running.set()
    try:
        while not stop.is_set():
            try:
                if process_once():
                    continue
            except (sqlite3.Error, OSError, ValueError, TypeError) as exc:
                log.warning("InsightFlow worker unavailable (%s)", type(exc).__name__)
            stop.wait(2)
    finally:
        running.clear()
