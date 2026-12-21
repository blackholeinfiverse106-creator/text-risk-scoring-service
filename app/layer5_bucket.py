from __future__ import annotations
"""
Sovereign Layer File: app/layer5_bucket.py

Bucket Ledger — External API adapter for Primary_Bucket_Owner service.

ALL persistence is external. This module contains:
  1. write_execution_record(payload) — submit execution record to Bucket
  2. verify_execution(trace_hash) — replay-verify a past execution
  3. Helper read methods for bucket entries

Authority Boundary:
  - This module ONLY adapts formatting and handles the network border.
  - Failures fail-open (log error, allow execution) as per architecture policy.
  - Pending deliveries are spooled until the remote artifact is verified.
"""


import hashlib
import sqlite3
import time
import random
from app import bucket_outbox as outbox
import json
import logging
import os
import re
from uuid import uuid4
from urllib.parse import quote
import requests
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)

# External service configuration
DEPLOYED_BUCKET_URL = "http://163.128.209.18:8012"
BUCKET_SERVICE_URL = os.environ.get("BUCKET_SERVICE_URL", DEPLOYED_BUCKET_URL)

class BucketReadError(RuntimeError):
    """Bucket could not provide a usable page."""


def _latest_parent(session: requests.Session) -> Optional[str]:
    base = BUCKET_SERVICE_URL.rstrip("/")
    response = session.get(f"{base}/bucket/chain-state", timeout=30.0, allow_redirects=False)
    if response.status_code == 404:
        response = session.get(f"{base}/bucket/latest-hash", timeout=30.0, allow_redirects=False)
    response.raise_for_status()
    head = response.json()
    if isinstance(head, dict):
        head = head.get("chain_state", head)
    if not isinstance(head, dict) or "last_hash" not in head:
        raise ValueError("Missing Bucket chain head")
    parent = head["last_hash"]
    if parent is None and head.get("artifact_count", 0) == 0:
        return None
    if not isinstance(parent, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", parent):
        raise ValueError("Invalid Bucket chain head")
    return parent


def compute_artifact_hash(artifact_dict: Dict[str, Any]) -> str:
    """Local replay checksum, excluding both names for the server receipt."""
    proof_input = {k: v for k, v in artifact_dict.items() if k not in {"hash", "artifact_hash"}}
    raw = json.dumps(proof_input, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _confirmed_artifact(artifact: dict, receipt: dict) -> dict:
    if receipt.get("artifact_id", artifact["artifact_id"]) != artifact["artifact_id"]:
        raise ValueError("Unexpected receipt ID")
    if (receipt.get("error") or receipt.get("success") is False or receipt.get("stored") is False
            or receipt.get("valid") is False or receipt.get("ok") is False):
        raise ValueError("Bucket declined the write")
    status = str(receipt.get("status", "")).lower()
    if status and status not in {"success", "ok", "stored", "created", "appended", "persisted"}:
        raise ValueError("Unconfirmed Bucket status")
    digest = receipt.get("hash") or receipt.get("artifact_hash")
    if digest is not None:
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
            raise ValueError("Invalid receipt hash")
        return {**artifact, "artifact_hash": digest, "hash": digest}

    return artifact


def write_execution_record(
    execution_id: str,
    decision: str,
    risk_score: float,
    confidence: float,
    trace_hash: str,
    request_payload: Optional[Dict[str, Any]] = None,
    dgic_snapshot: Optional[Dict[str, Any]] = None,
    failure_reason: Optional[str] = None,
    delivery: Optional[dict] = None,
) -> Optional[Dict[str, Any]]:
    """Return a confirmed record, or None without changing the execution verdict."""
    artifact = {
        "artifact_id": str(uuid4()),
        "trace_id": trace_hash or execution_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "schema_version": "1.0.0",
        "source_module_id": "text_risk_scoring_service",
        "artifact_type": "event_records",
        "payload": {
            "execution_id": execution_id,
            "request_payload": request_payload or {},
            "dgic_snapshot": dgic_snapshot or {},
            "decision": decision,
            "risk_score": risk_score,
            "confidence": confidence,
            "failure_reason": failure_reason,
            "trace_hash": trace_hash,
            "stage": "enforcement_gate",
            "pipeline": "SOVEREIGN_CORE",
        },
    }
    if os.getenv("RAJYA_LIVE_BUCKET_DEMO") == "1":
        artifact["payload"]["run_mode"] = "SIMULATED_CORE_LIVE_BUCKET"
        artifact["payload"]["simulated_services"] = ["Core", "KESHAV", "CET"]
    return submit_artifact(artifact, delivery)


def submit_artifact(artifact, delivery=None):
    if delivery is None:
        delivery = {}
    try:
        if os.getenv("RAJYA_OFFLINE_DEMO") == "1":
            job = dict(artifact=artifact, target=BUCKET_SERVICE_URL, id=artifact["artifact_id"],
                       stage="append", attempts=1, receipt={}, offline=True)
        else:
            background = (os.getenv("RAJYA_LIVE_BUCKET_DEMO") == "1"
                          and outbox.worker_ready(BUCKET_SERVICE_URL))
            outbox.enqueue(artifact, BUCKET_SERVICE_URL, background=background)
            delivery["bucket_delivery_id"] = artifact["artifact_id"]
            if background:
                delivery["bucket_status"] = "PENDING"
                return None
            job = outbox.claim(BUCKET_SERVICE_URL, artifact["artifact_id"])
            if not job:
                delivery["bucket_error"] = "Delivery already claimed by the retry worker"
                return None
        return _deliver(job, delivery)
    except (OSError, sqlite3.Error, RuntimeError, ValueError, TypeError) as exc:
        delivery["bucket_error"] = f"Delivery queue unavailable ({type(exc).__name__})"
        logger.exception("Bucket delivery unavailable for %s", artifact["artifact_id"])
        return None


def process_pending():
    job = outbox.claim(BUCKET_SERVICE_URL)
    if job:
        return _deliver(job, {})


class ParentConflict(ValueError):
    pass


class RejectedArtifact(ValueError):
    pass


def _lookup(session, job):
    artifact = job["artifact"]
    url = job["target"].rstrip("/") + "/bucket/artifact/" + quote(job["id"], safe="")
    response = session.get(url, timeout=40, allow_redirects=False)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    if response.status_code != 200:
        raise ValueError("Unexpected Bucket lookup status")
    record = response.json()
    if isinstance(record, dict):
        record = record.get("artifact", record)
    if not isinstance(record, dict) or any(k not in record or record[k] != v for k, v in artifact.items()):
        raise RejectedArtifact("Bucket returned a different record for this artifact ID")
    digest = record.get("hash") or record.get("artifact_hash")
    if digest and (not isinstance(digest, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", digest)):
        raise RejectedArtifact("Invalid hash in Bucket read-back")
    if digest and job["receipt"].get("hash") not in (None, digest):
        raise RejectedArtifact("Bucket receipt and read-back hashes disagree")
    if digest:
        job["receipt"]["hash"] = digest
    return record


def _checkpoint(job, stage):
    if job.get("offline"):
        job["stage"] = stage
    else:
        outbox.save(job, stage)


def _deliver(job, delivery):
    artifact = job["artifact"]
    url = job["target"].rstrip("/") + "/bucket/artifact"
    step = "verify previous write"
    try:
        with requests.Session() as session:
            if job["stage"] in ("check", "verify"):
                stored = _lookup(session, job)
                if stored:
                    return _finish(job, stored)
                if job["stage"] == "verify":
                    raise ValueError("Acknowledged artifact is not yet visible by ID")
                # A previous transport failure was followed by a definitive 404.
                # Reuse the same UUID only after checking the original destination.
            expected = None
            for attempt in range(3):
                step = "chain head"
                _checkpoint(job, "append")
                artifact["parent_hash"] = expected or _latest_parent(session)
                step = "append"
                _checkpoint(job, "check")
                response = session.post(url, json=dict(artifact), timeout=40, allow_redirects=False)
                conflict = response.status_code in (400, 409, 422) and "invalid parent_hash" in response.text.lower()
                receipt = None
                if response.status_code in (200, 201):
                    _checkpoint(job, "verify")
                    receipt = response.json()
                    conflict = isinstance(receipt, dict) and "invalid parent_hash" in str(receipt.get("error","")).lower()
                if conflict:
                    _checkpoint(job, "append")
                    if attempt == 2:
                        raise ParentConflict("Shared Bucket rejected three stale parent hashes")
                    match = re.search(r"Invalid parent_hash\. Expected: ([a-f0-9]{64})\b", response.text, re.I)
                    expected = match.group(1) if match else None
                    if not expected:
                        time.sleep(random.uniform(0.1, 0.5))
                    continue
                if response.status_code in (400, 401, 403, 404, 405, 413, 422):
                    raise RejectedArtifact(f"Bucket rejected append (HTTP {response.status_code})")
                response.raise_for_status()
                if not isinstance(receipt, dict):
                    raise ValueError("Missing usable Bucket receipt")
                step = "verify receipt"
                confirmed = _confirmed_artifact(artifact, receipt)
                job["receipt"]["hash"] = confirmed.get("hash")
                _checkpoint(job, "verify")
                stored = _lookup(session, job)
                if not stored:
                    raise ValueError("Receipt received but artifact is not yet visible by ID")
                return _finish(job, stored)
    except (requests.RequestException, ValueError, TypeError) as exc:
        if job["stage"] == "check" and not isinstance(exc, RejectedArtifact):
            try:
                with requests.Session() as session:
                    stored = _lookup(session, job)
                    if stored:
                        return _finish(job, stored)
            except (requests.RequestException, ValueError, TypeError) as lookup_error:
                if isinstance(lookup_error, RejectedArtifact):
                    exc = lookup_error
        detail = str(exc) if isinstance(exc, ValueError) and not isinstance(exc, requests.RequestException) else type(exc).__name__
        if getattr(exc, "response", None) is not None:
            detail += f" HTTP {exc.response.status_code}"
        error = f"{step}: {detail}"
        delivery["bucket_error"] = error
        if not job.get("offline"):
            outbox.defer(job, error, blocked=isinstance(exc, RejectedArtifact),
                         conflict=isinstance(exc, ParentConflict))
        return None


def _finish(job, record):
    meta = job["receipt"]
    meta.update(artifact_id=job["id"], parent_hash=record["parent_hash"])
    if not job.get("offline"):
        outbox.save(job, "stored")
    return {**record, **meta, "artifact_hash": meta.get("hash")}


# ============================================================
# Backward-compatible alias: write_bucket_entry
# ============================================================

def write_bucket_entry(
    execution_id: str,
    request_payload: Dict[str, Any],
    dgic_snapshot: Dict[str, Any],
    decision: str,
    risk_score: float,
    confidence: float,
    failure_reason: Optional[str],
    trace_hash: str,
) -> Optional[Dict[str, Any]]:
    """
    Legacy adapter — calls write_execution_record with the old signature.
    """
    return write_execution_record(
        execution_id=execution_id,
        decision=decision,
        risk_score=risk_score,
        confidence=confidence,
        trace_hash=trace_hash,
        request_payload=request_payload,
        dgic_snapshot=dgic_snapshot,
        failure_reason=failure_reason,
    )


# ============================================================
# API Read Methods
# ============================================================

def get_bucket_entries(limit: int = 100, offset: int = 0, trace_id: Optional[str] = None) -> list[dict]:
    params = {"limit": limit, "offset": offset}
    if trace_id:
        params["trace_id"] = trace_id
    try:
        response = requests.get(f"{BUCKET_SERVICE_URL.rstrip('/')}/bucket/artifacts",
                                params=params, timeout=5.0)
        response.raise_for_status()
        data = response.json()
        if isinstance(data, dict):
            data = data.get("artifacts", data.get("items"))
        if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
            raise ValueError("Malformed Bucket page")
        return data
    except (requests.RequestException, ValueError) as exc:
        raise BucketReadError("Bucket listing unavailable") from exc


def get_bucket_entry(artifact_id: str, *, timeout: float = 3.0) -> Optional[dict]:
    url = f"{BUCKET_SERVICE_URL.rstrip('/')}/bucket/artifact/{quote(artifact_id, safe='')}"
    try:
        response = requests.get(url, timeout=timeout)
        if response.status_code == 404:
            return None
        response.raise_for_status()
        data = response.json()
        if isinstance(data, dict):
            record = data.get("artifact", data)
            if isinstance(record, dict) and record.get("artifact_id") == artifact_id:
                return record
    except (requests.RequestException, ValueError):
        logger.warning("Could not read Bucket artifact %s", artifact_id)
    return None


# ============================================================
# verify_execution — Canonical Verify API (Phase 4)
# ============================================================

from app.enforcement_schemas import EvaluateActionRequest, SarathiEvaluateResponse, SarathiDecision
from app.layer1_sarathi import compute_trace_hash

# ============================================================
# Replay evaluation pipeline — NOT Sarathi decision logic.
# This exists solely for bucket replay verification.
# Sarathi itself contains ZERO decision logic.
# ============================================================

_DENY_RISK_THRESHOLD = 0.7
_AMBIGUOUS_DENY_THRESHOLD = 0.3


def _replay_evaluate_action(request: EvaluateActionRequest) -> SarathiEvaluateResponse:
    """
    Backward-compatible replay evaluation pipeline.
    Used ONLY for bucket replay verification — NOT for live pipeline decisions.
    
    This replays the Intelligence → DGIC → decision derivation pipeline
    to verify that stored bucket entries match their replayed output.
    
    Sarathi's primary role is token minting — this is a replay utility.
    """
    from app.layer3_dgic import (
        ingest_dgic_snapshot,
        adapt_dgic,
        DGICSnapshotError,
        EntropyBoundary,
    )
    from app.layer0_intelligence import compute_intelligence
    from typing import Optional

    trace_hash = compute_trace_hash(request)

    try:
        snapshot = ingest_dgic_snapshot(
            epistemic_state=request.dgic_epistemic_state.epistemic_state,
            entropy_score=request.dgic_epistemic_state.entropy_score,
            contradiction_flag=request.dgic_epistemic_state.contradiction_flag,
            lineage_hash=request.dgic_epistemic_state.lineage_hash,
            envelope_hash=request.dgic_epistemic_state.envelope_hash,
        )
    except DGICSnapshotError as e:
        return SarathiEvaluateResponse(
            execution_id=request.execution_id,
            risk_score=0.0,
            sarathi_decision=SarathiDecision.ABSTAIN,
            confidence=0.0,
            failure_reason=f"DGIC snapshot rejected: {str(e)}",
            trace_hash=trace_hash,
        )

    adapter_result = adapt_dgic(snapshot.dgic_input)

    if adapter_result.abstain:
        return SarathiEvaluateResponse(
            execution_id=request.execution_id,
            risk_score=0.0,
            sarathi_decision=SarathiDecision.ABSTAIN,
            confidence=0.0,
            failure_reason="Epistemic abstention: no grounded evidence available (DGIC UNKNOWN state). Caller must handle conservatively.",
            trace_hash=trace_hash,
        )

    intelligence = compute_intelligence(
        request.proposed_action,
        request.context_signals,
        adapter_result,
        request.execution_id,
    )

    final_risk = intelligence.final_risk
    confidence = intelligence.confidence
    decision: SarathiDecision
    failure_reason: Optional[str] = None

    if final_risk >= _DENY_RISK_THRESHOLD:
        decision = SarathiDecision.DENY
        failure_reason = f"Risk score {final_risk} exceeds governance threshold {_DENY_RISK_THRESHOLD}"
    elif snapshot.entropy_boundary == EntropyBoundary.CRITICAL:
        decision = SarathiDecision.DENY
        failure_reason = "CRITICAL entropy boundary exceeded. Action denied as fail-safe."
    elif (
        adapter_result.epistemic_state.value == "AMBIGUOUS"
        and final_risk >= _AMBIGUOUS_DENY_THRESHOLD
    ):
        decision = SarathiDecision.DENY
        failure_reason = (
            f"Ambiguous epistemic state with risk {final_risk} >= conservative threshold {_AMBIGUOUS_DENY_THRESHOLD}. Cannot allow action under epistemic uncertainty."
        )
    else:
        decision = SarathiDecision.ALLOW

    from app.layer3_dgic import verify_snapshot_integrity
    verify_snapshot_integrity(snapshot)

    return SarathiEvaluateResponse(
        execution_id=request.execution_id,
        risk_score=final_risk,
        sarathi_decision=decision,
        confidence=confidence,
        failure_reason=failure_reason,
        trace_hash=trace_hash,
    )


# Alias for backward compatibility
evaluate_action = _replay_evaluate_action


@dataclass(frozen=True)
class ReplayResult:
    """Result of replaying a single bucket entry (artifact)."""
    bucket_id: str
    trace_hash: str
    original_decision: str
    replayed_decision: str
    original_risk_score: float
    replayed_risk_score: float
    match: bool
    replay_proof_valid: bool
    error: Optional[str]


def verify_execution(trace_hash: str) -> Optional[ReplayResult]:
    """
    Replay-verify a past execution by its trace hash.

    Pipeline:
      1. Fetch artifact from external Bucket by trace_hash
      2. Verify artifact_hash integrity
      3. Reconstruct EvaluateActionRequest from stored payload
      4. Re-evaluate through Sarathi
      5. Compare decisions for byte-identical match

    Returns ReplayResult on success, None if artifact not found.
    """
    return verify_by_trace_hash(trace_hash)


def verify_bucket_entry(artifact: Dict[str, Any]) -> ReplayResult:
    """
    Replay-verify a single bucket artifact from the external Bucket Service.
    """
    execution_id = artifact.get("artifact_id", "UNKNOWN")
    payload = artifact.get("payload") or {}

    trace_hash = payload.get("trace_hash", "UNKNOWN")
    original_decision = payload.get("decision", "UNKNOWN")
    original_risk_score = payload.get("risk_score", 0.0)

    # Step 1: Verify replay proof / artifact hash
    recomputed_hash = compute_artifact_hash(artifact)
    stored_hash = artifact.get("artifact_hash") or artifact.get("hash")
    replay_proof_valid = recomputed_hash == stored_hash

    if not replay_proof_valid:
        logger.warning(
            f"Artifact hash mismatch for execution {execution_id}",
            extra={
                "event_type": "replay_proof_invalid",
                "execution_id": execution_id,
            },
        )

    # Step 2: Reconstruct EvaluateActionRequest
    request_payload = payload.get("request_payload")
    if not request_payload:
        return ReplayResult(
            bucket_id=execution_id,
            trace_hash=trace_hash,
            original_decision=original_decision,
            replayed_decision="ERROR",
            original_risk_score=original_risk_score,
            replayed_risk_score=0.0,
            match=False,
            replay_proof_valid=replay_proof_valid,
            error="Missing request_payload in artifact",
        )

    try:
        request = EvaluateActionRequest(**request_payload)
    except Exception as e:
        return ReplayResult(
            bucket_id=execution_id,
            trace_hash=trace_hash,
            original_decision=original_decision,
            replayed_decision="ERROR",
            original_risk_score=original_risk_score,
            replayed_risk_score=0.0,
            match=False,
            replay_proof_valid=replay_proof_valid,
            error=f"Failed to reconstruct request: {str(e)}",
        )

    # Step 3: Re-evaluate through Sarathi
    try:
        replayed_response = evaluate_action(request)
    except Exception as e:
        return ReplayResult(
            bucket_id=execution_id,
            trace_hash=trace_hash,
            original_decision=original_decision,
            replayed_decision="ERROR",
            original_risk_score=original_risk_score,
            replayed_risk_score=0.0,
            match=False,
            replay_proof_valid=replay_proof_valid,
            error=f"Replay evaluation failed: {str(e)}",
        )

    # Step 4: Compare decisions
    replayed_decision = replayed_response.sarathi_decision.value
    match = (
        original_decision == replayed_decision
        and original_risk_score == replayed_response.risk_score
        and trace_hash == replayed_response.trace_hash
    )

    result = ReplayResult(
        bucket_id=execution_id,
        trace_hash=trace_hash,
        original_decision=original_decision,
        replayed_decision=replayed_decision,
        original_risk_score=original_risk_score,
        replayed_risk_score=replayed_response.risk_score,
        match=match,
        replay_proof_valid=replay_proof_valid,
        error=None,
    )

    logger.info(
        f"Replay verification: {'PASS' if match else 'FAIL'} | execution_id={execution_id}",
        extra={
            "event_type": "replay_verification",
            "execution_id": execution_id,
            "match": match,
            "replay_proof_valid": replay_proof_valid,
        },
    )

    return result


def verify_all(limit: int = 100, offset: int = 0) -> List[ReplayResult]:
    """Bound each replay to one requested page of the shared ledger."""
    return [
        verify_bucket_entry(entry)
        for entry in get_bucket_entries(limit=limit, offset=offset)
        if entry.get("source_module_id") in {"text_risk_scoring_service", "bhiv_enforcement_gate"}
    ]


def verify_by_trace_hash(trace_hash: str) -> Optional[ReplayResult]:
    """Use Bucket's trace filter so older records remain reachable beyond page one."""
    for entry in get_bucket_entries(trace_id=trace_hash):
        payload = entry.get("payload") or {}
        if payload.get("trace_hash") == trace_hash or entry.get("artifact_id") == trace_hash:
            return verify_bucket_entry(entry)
    entry = get_bucket_entry(trace_hash)
    return verify_bucket_entry(entry) if entry else None
