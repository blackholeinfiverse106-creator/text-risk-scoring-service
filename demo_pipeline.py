import argparse
import os
import requests
import json
import uuid
import hashlib

# Ensure your FastAPI server is running on port 8000
BASE_URL = os.getenv("DEMO_GATEWAY_URL", "http://127.0.0.1:8000").rstrip("/")

def compute_envelope_hash(version: str, lineage_hash: str, payload_dict: dict) -> str:
    payload_str = json.dumps(payload_dict, sort_keys=True)
    raw = f"{version}|{lineage_hash}|{payload_str}"
    return hashlib.sha256(raw.encode()).hexdigest()

def build_payload():
    lineage_hash = hashlib.sha256(b"demo-lineage").hexdigest()

    payload_dict = {
        "epistemic_state": "KNOWN",
        "entropy_score": 0.1,
        "contradiction_flag": False
    }

    envelope_hash = compute_envelope_hash("schema_v1", lineage_hash, payload_dict)

    return {
        "execution_id": f"demo-exec-{uuid.uuid4().hex[:8]}",
        "actor": os.getenv("DEMO_AGENT", "edumentor_agent"),
        "proposed_action": "Explain the water cycle in one sentence.",
        "source_system": "MARINE_INTELLIGENCE",
        "context_signals": [
            {
                "signal_id": "sig-001",
                "signal_type": "security_threat",
                "value": 0.15,
                "source": "firewall-sensor-1"
            }
        ],
        "dgic_epistemic_state": {
            "epistemic_state": payload_dict["epistemic_state"],
            "entropy_score": payload_dict["entropy_score"],
            "contradiction_flag": payload_dict["contradiction_flag"],
            "lineage_hash": lineage_hash,
            "envelope_hash": envelope_hash
        }
    }


def run_end_to_end_demo(client=requests, base_url=BASE_URL):
    payload = build_payload()
    execution_id = payload["execution_id"]
    print(f"Submitting {execution_id} to {base_url} for {payload['actor']}...", flush=True)
    try:
        response = client.post(f"{base_url}/api/v1/sutradhara/invoke", json=payload, timeout=(5, 360))
        response.raise_for_status()
        result = response.json()
    except requests.ConnectionError as exc:
        raise SystemExit(f"Cannot connect to {base_url}. Start python run_backend.py or set DEMO_GATEWAY_URL. {exc}") from None
    except (requests.RequestException, ValueError) as exc:
        raise SystemExit(f"Gateway request failed for {execution_id}. Check the trace before retrying. {exc}") from None
    if not isinstance(result, dict) or result.get("execution_id") != execution_id:
        raise SystemExit("Gateway response did not match the demo execution ID.")
    print(json.dumps(result, indent=2))
    try:
        traces = client.get(f"{base_url}/api/v1/niyantran/traces", timeout=10,
                            params={"include_offline": os.getenv("RAJYA_OFFLINE_DEMO") == "1"})
        traces.raise_for_status()
        trace = next(t for t in traces.json() if isinstance(t, dict) and t.get("execution_id") == execution_id)
    except (requests.RequestException, ValueError, StopIteration, TypeError):
        print("Trace unavailable. The invocation result above still applies.")
        trace = {}
    for label, key in [("DGIC", "dgic_state"), ("KESHAV", "keshav_status"),
                       ("RAJYA", "rajya_verdict"), ("Sarathi", "sarathi_status"),
                       ("Core", "core_status"), ("InsightFlow", "insightflow_status")]:
        print(f"{label}: {trace.get(key, 'UNKNOWN')}")
    if trace.get("insightflow_audit_id"):
        print("InsightFlow audit ID:", trace["insightflow_audit_id"])
    if trace.get("insightflow_decision_id"):
        print("InsightFlow decision ID:", trace["insightflow_decision_id"])
    print("Bucket status:", result.get("bucket_status", "UNKNOWN"))
    if os.getenv("RAJYA_OFFLINE_DEMO") != "1" and trace.get("insightflow_status") == "NOT_CONFIGURED":
        print("Set INSIGHTFLOW_TOKEN in .env or the sending process to enable telemetry.")
    if trace.get("insightflow_status") == "ACCESS_DENIED":
        print("Insight access denied. Check INSIGHTFLOW_TOKEN and INSIGHT_CLIENT_ID.")
    if result.get("bucket_status") == "PENDING":
        print("Queued for live Bucket verification. Follow this execution in the panel.")
    if result.get("bucket_status") == "UNCONFIRMED":
        if result.get("bucket_delivery_id"):
            print("Delivery ID:", result["bucket_delivery_id"])
            print("Keep the gateway running for recovery. Check the panel before creating another run.")
        else:
            print(f"Check gateway logs for {execution_id} before resubmitting.")
    print(f"Panel: {BASE_URL}/panel (start python run_backend.py if needed)")
    return result


def run_simulated_demo(*, live_bucket: bool):
    """Run in a standalone CLI process. Reject any unexpected outbound request."""
    from contextlib import ExitStack
    from unittest.mock import patch
    from urllib.parse import urlsplit
    try:
        from fastapi.testclient import TestClient
    except (ImportError, RuntimeError) as exc:
        raise SystemExit("Simulated demo requires fastapi and httpx. Install requirements.txt and httpx==0.27.2.") from exc
    from app.main import app
    from app import layer5_bucket as ledger

    from app.insight_client import endpoints, settings
    insight_urls = set(endpoints(settings()).values()) if live_bucket else set()
    real_request = requests.Session.request
    with ExitStack() as stack:
        if live_bucket:
            print(f"Simulated Core, KESHAV and CET | LIVE Bucket {ledger.DEPLOYED_BUCKET_URL}", flush=True)
            stack.enter_context(patch.object(ledger, "BUCKET_SERVICE_URL", ledger.DEPLOYED_BUCKET_URL))
        else:
            import mock_bucket_service
            print("OFFLINE DEMO | Simulated Core, KESHAV and CET | Local demo Bucket only", flush=True)
            bucket = stack.enter_context(TestClient(mock_bucket_service.app))
        stack.enter_context(patch.dict(os.environ, BUCKET_RETRY_WORKER="0", INSIGHTFLOW_WORKER="0"))
        gateway = stack.enter_context(TestClient(app))

        def dispatch(session, method, url, **kwargs):
            path = urlsplit(url).path
            data = kwargs.get("json")
            if method.upper() == "POST" and url in insight_urls:
                kwargs["allow_redirects"] = False
                return real_request(session, method, url, **kwargs)
            if path.startswith("/bucket/"):
                if live_bucket:
                    if not url.startswith(ledger.DEPLOYED_BUCKET_URL + "/bucket/"):
                        raise requests.ConnectionError("Unexpected Bucket destination")
                    kwargs["allow_redirects"] = False
                    return real_request(session, method, url, **kwargs)
                res = bucket.request(method, path, json=data, params=kwargs.get("params"))
                body, code = res.json(), res.status_code
            elif path == "/api/v1/analysis/preview":
                body = {"trace_id": data["trace_id"], "execution_id": data["execution_id"],
                        "severity": "LOW", "impact_score": 0, "root_cause": None,
                        "resolution_signal": None, "timestamp": "2026-12-19T00:00:00Z"}
                code = 200
            elif path in {"/execute_task", "/validate"}:
                body, code = {"status": "success"}, 200
            else:
                raise requests.ConnectionError("Outbound requests disabled in offline demo")
            response = requests.Response()
            response.status_code = code
            response._content = json.dumps(body).encode()
            return response

        with patch.dict(os.environ, RAJYA_OFFLINE_DEMO=str(int(not live_bucket)),
                        RAJYA_LIVE_BUCKET_DEMO=str(int(live_bucket)), DGIC_SERVICE_URL=""), \
                patch.object(requests.Session, "request", dispatch):
            return run_end_to_end_demo(gateway, "http://testserver")


def check_insightflow():
    """Submit one clearly marked synthetic event without invoking the pipeline."""
    from app.insight_client import send_telemetry

    decision_id = str(uuid.uuid4())
    trace_hash = hashlib.sha256(decision_id.encode()).hexdigest()
    receipt = send_telemetry(decision_id, "DENY", 0.0, 1.0, trace_hash,
                            test_event=True)
    print(f"InsightFlow: {receipt.status} | Decision ID: {decision_id}")
    if receipt.audit_id:
        print("Audit ID:", receipt.audit_id)
    return receipt.status


def run_offline_demo():
    return run_simulated_demo(live_bucket=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Submit a sample task to the configured gateway.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--offline", action="store_true", help="Run locally with simulated external services")
    modes.add_argument("--live-bucket", action="store_true",
                       help="Simulate Core, KESHAV and CET and append a labelled demo to the deployed Bucket")
    modes.add_argument("--check-insightflow", action="store_true",
                       help="Send one synthetic InsightFlow event without a Core or Bucket request")
    args = parser.parse_args()
    if args.check_insightflow:
        raise SystemExit(0 if check_insightflow() == "SENT" else 1)
    if args.live_bucket:
        result = run_simulated_demo(live_bucket=True)
        if result.get("bucket_status") not in ("STORED", "PENDING"):
            raise SystemExit("Deployed Bucket storage was not confirmed. No local Bucket fallback was used.")
    elif args.offline:
        run_offline_demo()
    else:
        run_end_to_end_demo()
