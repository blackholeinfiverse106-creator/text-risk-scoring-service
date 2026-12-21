"""Transport for RAJYA telemetry. No authority over the execution verdict."""
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5

from dotenv import dotenv_values

import requests

logger = logging.getLogger(__name__)

INSIGHTBRIDGE_URL = "http://163.128.209.18:8029"
INSIGHTCORE_URL = "http://163.128.209.18:8030"
INSIGHTFLOW_URL = "http://163.128.209.18:8031"


ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


def settings():
    # Load only the Insight settings. Process-level values take precedence.
    local = dotenv_values(ENV_FILE, interpolate=False, encoding="utf-8-sig")
    defaults = {
        "INSIGHTFLOW_URL": INSIGHTFLOW_URL,
        "INSIGHTCORE_URL": INSIGHTCORE_URL,
        "INSIGHTBRIDGE_URL": INSIGHTBRIDGE_URL,
        "INSIGHT_CLIENT_ID": "text_risk_scoring_service",
        "INSIGHTFLOW_TOKEN": "",
        "INSIGHT_CLIENT_SECRET": "",
        "INSIGHTBRIDGE_RESOURCE": "",
        "INSIGHTBRIDGE_ACTION": "",
    }
    return {name: (os.environ.get(name, local.get(name, default)) or "").strip()
            for name, default in defaults.items()}


def endpoints(config):
    return {
        "flow": config["INSIGHTFLOW_URL"].rstrip("/") + "/telemetry/ingest",
        "core": config["INSIGHTCORE_URL"].rstrip("/") + "/auth/issue",
        "bridge": config["INSIGHTBRIDGE_URL"].rstrip("/") + "/enforce",
    }


class AccessDenied(Exception):
    pass


def _post(url: str, payload: dict, headers: dict | None = None) -> dict:
    response = requests.post(
        url, json=payload, headers=headers or {},
        timeout=(15, 15), allow_redirects=False,
    )
    if response.status_code in (401, 403):
        raise AccessDenied
    if not 200 <= response.status_code < 300:
        raise ValueError("Insight request rejected")
    body = response.json()
    if not isinstance(body, dict) or body.get("error") or body.get("success") is False:
        raise ValueError("Invalid Insight response")
    return body


def authorize_telemetry(client_id: str, secret: str, resource: str, action: str, urls: dict) -> bool:
    """Use InsightCore's JWT only for the configured InsightBridge permission."""
    auth = _post(urls["core"],
                 {"client_id": client_id, "client_secret": secret})
    token = auth.get("access_token") or auth.get("token") or auth.get("jwt")
    if not isinstance(token, str) or not token.strip():
        return False
    verdict = _post(urls["bridge"],
                    {"resource": resource, "action": action},
                    {"Authorization": f"Bearer {token}"})
    if "decision" in verdict:
        return verdict["decision"] == "ALLOW" and verdict.get("allowed") is not False
    return verdict.get("allowed") is True


def flow_decision_id(execution_id: str) -> str:
    """Use the canonical UUID form for Flow and retain the RAJYA ID in the event."""
    try:
        return str(UUID(execution_id))
    except ValueError:
        return str(uuid5(NAMESPACE_URL, f"urn:rajya:execution:{execution_id}"))


def send_telemetry(execution_id: str, decision: str, risk: float, confidence: float,
                   trace_hash: str, *, test_event: bool = False) -> str:
    """InsightFlow uses its own token, independent of the optional Bridge check."""
    if os.getenv("RAJYA_OFFLINE_DEMO") == "1":
        return "NOT_CONFIGURED"
    try:
        config = settings()
        urls = endpoints(config)
        flow_token = config["INSIGHTFLOW_TOKEN"]
        client_id = config["INSIGHT_CLIENT_ID"]
        if not flow_token or not client_id:
            return "NOT_CONFIGURED"
        permission = (config["INSIGHT_CLIENT_SECRET"], config["INSIGHTBRIDGE_RESOURCE"],
                      config["INSIGHTBRIDGE_ACTION"])
        if any(permission):
            if not all(permission):
                return "INCOMPLETE_CONFIG"
            if not authorize_telemetry(client_id, *permission, urls=urls):
                return "ACCESS_DENIED"

        event = {
            "event_type": "decision.made",
            "decision_id": flow_decision_id(execution_id),
            "client_id": client_id,
            "decision": decision,
            "reason": f"execution_id={execution_id} risk={risk} confidence={confidence} trace_hash={trace_hash}",
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        if test_event:
            event["reason"] = "Synthetic connectivity check only. No task executed."
        elif os.getenv("RAJYA_LIVE_BUCKET_DEMO") == "1":
            event["reason"] = "SIMULATED_CORE_LIVE_BUCKET (Core, KESHAV, CET simulated) " + event["reason"]
        receipt = _post(urls["flow"],
                        event, {"X-Insight-Token": flow_token})
        if (receipt.get("status") == "ingested"
                and receipt.get("decision_id") == event["decision_id"]
                and receipt.get("accepted") is not False and receipt.get("ok") is not False):
            return "SENT"
        return "UNCONFIRMED"
    except AccessDenied:
        return "ACCESS_DENIED"
    except (OSError, ValueError, TypeError) as exc:
        # Do not log response bodies, credentials or request headers.
        logger.warning("Insight delivery failed for %s (%s)", execution_id, type(exc).__name__)
        return "UNCONFIRMED"
