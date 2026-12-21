"""KESHAV analytics on the local risk check, without dispatching another workflow."""
import logging
import os

import requests
from pydantic import AwareDatetime, BaseModel, Field, ValidationError
from typing import Literal

logger = logging.getLogger(__name__)
KESHAV_SERVICE_URL = "http://163.128.209.18:5003"


class KeshavAnalysis(BaseModel):
    trace_id: str
    execution_id: str
    root_cause: str | None
    resolution_signal: str | None
    impact_score: float = Field(ge=0, allow_inf_nan=False)
    severity: Literal["LOW", "MEDIUM", "HIGH"]
    timestamp: AwareDatetime


class KeshavIdentityError(ValueError):
    """The service returned an analysis for a different invocation."""


def analyze_with_keshav(execution_id: str, trace_hash: str, *, decision: str,
                        risk_score: float) -> dict | None:
    base = os.getenv("KESHAV_SERVICE_URL", KESHAV_SERVICE_URL).rstrip("/")
    # RAJYA handles consumption here. /analyze can dispatch to TANTRA separately.
    endpoint = f"{base}/api/v1/analysis/preview"
    passed = decision == "ALLOW"
    payload = {
        "trace_id": trace_hash,
        "execution_id": execution_id,
        "tasks": [{"task_id": "risk_check", "depends_on": []}],
        "constraint_results": [{
            "task_id": "risk_check", "is_valid": passed, "unsatisfied_dependencies": [],
        }],
        "propagation_results": [{
            "task_id": "risk_check", "affected_tasks": [],
            "impact_score": 0.0 if passed else risk_score,
        }],
    }
    try:
        response = requests.post(endpoint, json=payload, timeout=15, allow_redirects=False)
        if response.status_code != 200:
            logger.warning("KESHAV returned HTTP %s", response.status_code)
            return None
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        logger.warning("KESHAV unavailable (%s)", type(exc).__name__)
        return None

    if not isinstance(data, dict) or not data:
        return None
    if data.get("trace_id") != trace_hash or data.get("execution_id") != execution_id:
        raise KeshavIdentityError("KESHAV trace or execution ID mismatch")
    try:
        return KeshavAnalysis.model_validate(data).model_dump(mode="json")
    except ValidationError:
        logger.warning("KESHAV returned an invalid analysis for %s", execution_id)
        return None
