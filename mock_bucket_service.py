"""Local SQLite implementation of the gateway's Bucket HTTP contract."""
import json
import os
from contextlib import contextmanager
from app.niyantran_streamer import local_database
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from app.layer5_bucket import compute_artifact_hash

app = FastAPI(title="Mock External Bucket Service")



class ArtifactRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    artifact_id: str = Field(min_length=1)
    trace_id: str = Field(min_length=1)
    source_module_id: str
    schema_version: str
    timestamp_utc: str
    artifact_type: str
    payload: dict[str, Any]
    parent_hash: str | None = None


@contextmanager
def _ledger():
    name = "offline.sqlite3" if os.getenv("RAJYA_OFFLINE_DEMO") == "1" else "mock.sqlite3"
    with local_database(name) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS artifacts (
            id INTEGER PRIMARY KEY, artifact_id TEXT UNIQUE, trace_id TEXT, hash TEXT, body TEXT
        )""")
        yield db


def _head(db):
    row = db.execute("SELECT hash FROM artifacts ORDER BY id DESC LIMIT 1").fetchone()
    return row[0] if row else None


@app.get("/bucket/latest-hash")
def latest_hash():
    with _ledger() as db:
        db.execute("BEGIN")
        return {"last_hash": _head(db), "artifact_count": db.execute("SELECT COUNT(*) FROM artifacts").fetchone()[0]}


@app.get("/bucket/chain-state")
def chain_state():
    return {"chain_state": latest_hash(), "status": "success", "storage_type": "append_only"}


@app.post("/bucket/artifact")
def record_artifact(artifact: ArtifactRequest):
    with _ledger() as db:
        db.execute("BEGIN IMMEDIATE")
        if artifact.schema_version != "1.0.0":
            raise HTTPException(400, "Unsupported schema version")
        if db.execute("SELECT 1 FROM artifacts WHERE artifact_id=?", (artifact.artifact_id,)).fetchone():
            raise HTTPException(409, "Duplicate artifact_id")
        if artifact.parent_hash != _head(db):
            raise HTTPException(400, "Invalid parent_hash")
        entry = artifact.model_dump()
        entry["hash"] = compute_artifact_hash(entry)
        db.execute("INSERT INTO artifacts (artifact_id, trace_id, hash, body) VALUES (?, ?, ?, ?)",
                   (artifact.artifact_id, artifact.trace_id, entry["hash"], json.dumps(entry)))
        return {"status": "success", "artifact_id": artifact.artifact_id, "hash": entry["hash"]}


@app.get("/bucket/artifacts")
def get_artifacts(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0),
                  trace_id: str | None = None):
    with _ledger() as db:
        db.execute("BEGIN")
        where = " WHERE trace_id=?" if trace_id is not None else ""
        params = (trace_id,) if trace_id is not None else ()
        total = db.execute("SELECT COUNT(*) FROM artifacts" + where, params).fetchone()[0]
        rows = db.execute("SELECT body FROM artifacts" + where + " ORDER BY id LIMIT ? OFFSET ?",
                          (*params, limit, offset))
        page = [json.loads(row[0]) for row in rows]
        return {"artifacts": page, "count": len(page), "total": total, "limit": limit, "offset": offset}


@app.get("/bucket/artifact/{artifact_id}")
def get_artifact(artifact_id: str):
    with _ledger() as db:
        row = db.execute("SELECT body FROM artifacts WHERE artifact_id=?", (artifact_id,)).fetchone()
        if row:
            return json.loads(row[0])
    raise HTTPException(status_code=404, detail="Not Found")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8001)
