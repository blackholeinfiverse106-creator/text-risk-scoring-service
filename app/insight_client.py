"""Independent InsightFlow audit delivery. No authority over the RAJYA verdict."""
import logging
import os
import random
import sqlite3
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import requests
from dotenv import dotenv_values

logger = logging.getLogger(__name__)
ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
CLIENT_ID = "text_risk_scoring_service"


@dataclass(frozen=True)
class FlowReceipt:
    status: str
    audit_id: str | None = None
    delivery_id: str | None = None


def settings():
    local = dotenv_values(ENV_FILE, interpolate=False, encoding="utf-8-sig")
    defaults = {"INSIGHTFLOW_ENABLED": "false", "INSIGHTFLOW_URL": "",
                "INSIGHT_CLIENT_ID": CLIENT_ID, "INSIGHTFLOW_TOKEN": ""}
    return {name: (os.environ.get(name, local.get(name, default)) or "").strip()
            for name, default in defaults.items()}


def configuration_problem(config):
    if config["INSIGHTFLOW_ENABLED"].lower() not in {"true", "1", "yes"}:
        return "DISABLED"
    if not config["INSIGHTFLOW_TOKEN"] or not config["INSIGHTFLOW_URL"]:
        return "NOT_CONFIGURED"
    try:
        base = urlsplit(config["INSIGHTFLOW_URL"])
        if (base.scheme != "https" or not base.hostname or base.username is not None
                or base.query or base.fragment or config["INSIGHT_CLIENT_ID"] != CLIENT_ID):
            return "INCOMPLETE_CONFIG"
    except ValueError:
        return "INCOMPLETE_CONFIG"
    return None


def endpoints(config):
    base = config["INSIGHTFLOW_URL"].rstrip("/")
    return {"flow": base + "/telemetry/ingest", "lookup": base + "/telemetry",
            "ready": base + "/ready"}


def _ingest(url, event, headers):
    # The server compares the entire event, including its timestamp, on replay.
    for attempt in range(3):
        try:
            response = requests.post(url, json=event, headers=headers,
                                     timeout=(3, 7), allow_redirects=False)
            if response.status_code != 503 or attempt == 2:
                return response
        except requests.Timeout:
            if attempt == 2:
                raise
        time.sleep(random.uniform(0.1, 0.25) * 2**attempt)


def _verify_audit(url, event, audit_id, headers):
    params = {key: event[key] for key in ("client_id", "decision_id", "execution_id", "trace_id")}
    params["audit_id"] = audit_id
    response = requests.get(url, params=params, headers=headers, timeout=(3, 7),
                            allow_redirects=False)
    if response.status_code != 200:
        return False
    data = response.json()
    rows = data.get("events") if isinstance(data, dict) else None
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        return False
    row = rows[0]
    if row.get("audit_id") != audit_id or not isinstance(row.get("timestamp"), str):
        return False
    return (all(row.get(k) == v for k, v in event.items() if k != "timestamp")
            and datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
            == datetime.fromisoformat(event["timestamp"].replace("Z", "+00:00")))


def send_telemetry(execution_id: str, decision: str, risk: float, confidence: float,
                   trace_hash: str, *, bucket_artifact_id: str | None = None,
                   test_event: bool = False) -> FlowReceipt:
    if os.getenv("RAJYA_OFFLINE_DEMO") == "1":
        return FlowReceipt("NOT_CONFIGURED")
    try:
        config = settings()
        problem = configuration_problem(config)
        if problem:
            return FlowReceipt(problem)

        event = {
            "event_type": "enforcement_decision",
            "decision_id": execution_id,
            "execution_id": execution_id,
            "client_id": CLIENT_ID,
            "decision": decision,
            "trace_id": trace_hash,
            "risk_score": risk,
            "confidence": confidence,
            "reason": f"RAJYA enforcement decision for {execution_id}",
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        if bucket_artifact_id:
            event["bucket_artifact_id"] = bucket_artifact_id
        if test_event:
            event["reason"] = "Synthetic connectivity check only. No task executed."
        elif os.getenv("RAJYA_LIVE_BUCKET_DEMO") == "1":
            event["reason"] = "SIMULATED_CORE_LIVE_BUCKET (Core, KESHAV, CET simulated)"

        if test_event:
            return deliver(event, config, test_event=True)
        from app.flow_outbox import submit
        return submit(event, config)
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        logger.warning("Insight delivery unavailable for %s (%s)", execution_id, type(exc).__name__)
        return FlowReceipt("UNCONFIRMED")


def deliver(event, config, *, test_event=False):
    """Send an immutable event. Replays retain its decision ID and timestamp."""
    execution_id = event["decision_id"]
    token = config["INSIGHTFLOW_TOKEN"]
    try:
        urls = endpoints(config)
        headers = {"X-Insight-Token": token}
        if test_event:
            ready = requests.get(urls["ready"], timeout=(3, 7), allow_redirects=False)
            if ready.status_code != 200 or ready.json() != {"status": "ready"}:
                return FlowReceipt("NOT_READY")
        response = _ingest(urls["flow"], event, headers)
        if response.status_code == 409:
            return FlowReceipt("CONFLICT")
        if response.status_code in (401, 403):
            return FlowReceipt("ACCESS_DENIED")
        if response.status_code == 422:
            return FlowReceipt("INVALID_PAYLOAD")
        if response.status_code != 200:
            return FlowReceipt("UNCONFIRMED")
        receipt = response.json()
        if (isinstance(receipt, dict) and receipt.get("status") == "ingested"
                and receipt.get("decision_id") == execution_id
                and isinstance(receipt.get("audit_id"), str) and receipt["audit_id"].strip()
                and not receipt.get("error") and receipt.get("success") is not False):
            if test_event:
                try:
                    verified = _verify_audit(urls["lookup"], event, receipt["audit_id"], headers)
                except (OSError, ValueError, TypeError):
                    verified = False
                if not verified:
                    return FlowReceipt("LOOKUP_UNCONFIRMED", receipt["audit_id"])
            return FlowReceipt("SENT", receipt["audit_id"])
    except (OSError, ValueError, TypeError) as exc:
        logger.warning("Insight delivery failed for %s (%s)", execution_id, type(exc).__name__)
    return FlowReceipt("UNCONFIRMED")
