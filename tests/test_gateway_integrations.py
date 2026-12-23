"""Exercise outbound adapters and the UI's data source with no live side effects."""
from unittest.mock import Mock
from urllib.parse import urlsplit
from uuid import UUID

import pytest
import requests
from fastapi.testclient import TestClient

import mock_bucket_service as bucket
from app import layer5_bucket as ledger
from app.insight_client import send_telemetry
from app.layer3_dgic import compute_envelope_hash
from app.main import app

gateway = TestClient(app)


@pytest.fixture
def services(monkeypatch):
    for name in ("KESHAV_SERVICE_URL", "INSIGHTBRIDGE_URL", "INSIGHTCORE_URL", "INSIGHTFLOW_URL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("INSIGHTFLOW_ENABLED", "true")
    monkeypatch.setenv("INSIGHTFLOW_URL", "https://example.invalid")
    mock_bucket = TestClient(bucket.app)
    calls = []
    overrides = {}

    def dispatch(session, method, url, **kwargs):
        path = urlsplit(url).path
        calls.append((url, kwargs))
        data = kwargs.get("json")
        if path in overrides:
            return overrides[path](data)
        if path.startswith("/bucket/"):
            res = mock_bucket.request(method, path, json=data, params=kwargs.get("params"))
            return reply(res.json(), res.status_code)
        if path == "/api/v1/analysis/preview":
            return reply({"trace_id": data["trace_id"], "execution_id": data["execution_id"],
                          "severity": "LOW", "impact_score": 0, "root_cause": None,
                          "resolution_signal": None, "timestamp": "2026-12-19T00:00:00Z"})
        if path == "/auth/issue":
            return reply({"access_token": "core-jwt"})
        if path == "/enforce":
            return reply({"decision": "ALLOW"})
        if path == "/ready":
            return reply({"status": "ready"})
        if path == "/telemetry":
            return reply({"events": [{**calls[-2][1]["json"], "audit_id": "audit-1"}]})
        if path == "/telemetry/ingest":
            return reply({"status": "ingested", "decision_id": data["decision_id"], "audit_id": "audit-1"})
        if path in {"/execute_task", "/validate"}:
            return reply({"status": "success"})
        pytest.fail(f"Unexpected outbound call to {path}")

    monkeypatch.setattr(requests.Session, "request", dispatch)
    return calls, overrides, mock_bucket


def reply(body, status=200):
    import json
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps(body).encode()
    return response


def invoke(execution_id="case-1", action="Generate a daily report"):
    state = {"epistemic_state": "KNOWN", "entropy_score": 0.1, "contradiction_flag": False}
    snapshot = {**state, "lineage_hash": "a" * 64,
                "envelope_hash": compute_envelope_hash("schema_v1", "a" * 64, state)}
    r = gateway.post("/api/v1/sutradhara/invoke", json={
        "execution_id": execution_id, "actor": "local-test", "source_system": "AI_BEING",
        "proposed_action": action, "dgic_epistemic_state": snapshot,
    })
    assert r.status_code == 200
    trace = gateway.get("/api/v1/niyantran/traces").json()[0]
    assert trace["execution_id"] == execution_id
    return r.json(), trace


def test_gateway_mock_bucket_roundtrip(services):
    calls, _, mock = services
    first, trace = invoke()
    assert first["enforcement_decision"] == "ALLOW"
    assert first["bucket_status"] == trace["bucket_status"] == "STORED"
    assert trace["bucket_persistence"] is True
    assert trace["keshav_status"] == "CONSUMED"
    assert trace["insightflow_status"] == "NOT_CONFIGURED"
    assert calls[0][0] == "http://163.128.209.18:5003/api/v1/analysis/preview"
    assert calls[0][1]["json"]["constraint_results"][0]["is_valid"] is True
    assert calls[0][1]["json"]["propagation_results"][0]["impact_score"] == 0
    second, _ = invoke("case-2")
    records = mock.get("/bucket/artifacts").json()["artifacts"]
    assert len(records) == 2
    assert records[0]["parent_hash"] is None
    assert records[1]["parent_hash"] == records[0]["hash"]
    assert records[1]["hash"] == mock.get("/bucket/latest-hash").json()["last_hash"]
    assert records[1]["trace_id"] == second["trace_hash"]
    assert UUID(first["bucket_artifact_id"]).version == 4
    assert ledger.get_bucket_entry(first["bucket_artifact_id"]) == records[0]
    assert gateway.get("/api/v1/bucket/entries?offset=1&limit=1").json() == records[1:]
    assert gateway.post("/api/v1/bucket/replay_all").json()["passed"] == 2
    replay = gateway.post("/api/v1/bucket/replay/" + first["trace_hash"]).json()
    assert replay["match"] and replay["replay_proof_valid"]
    assert gateway.get("/panel").status_code == 200
    assert "bucket_status" in gateway.get("/panel").text


@pytest.mark.parametrize("response", [
    reply({"error": "rejected"}, 422), reply({"status": "failed", "hash": "f" * 64}),
    reply({}), reply({"status": "success"}), reply({"hash": "wrong"}),
    reply({"artifact_id": "unrelated", "hash": "a" * 64}), reply({"status": "pending"}, 202),
    reply(None), requests.ReadTimeout(),
])
def test_dashboard_never_confirms_failed_storage(services, response):
    _, overrides, _ = services
    overrides["/bucket/artifact"] = Mock(side_effect=[response])
    result, trace = invoke()
    assert result["enforcement_decision"] == "ALLOW"
    assert result["bucket_status"] == trace["bucket_status"] == "UNCONFIRMED"
    assert trace["bucket_persistence"] is False
    assert trace["bucket_artifact_id"] is None
    overrides["/bucket/artifact"].assert_called_once()


def test_unattempted_is_distinct_from_unconfirmed(services):
    calls, _, _ = services
    result, trace = invoke(action="kill murder attack scam")
    assert result["enforcement_decision"] == "DENY"
    assert result["bucket_status"] == trace["bucket_status"] == "NOT_ATTEMPTED"
    assert not trace["bucket_persistence"]
    assert not any("/bucket/" in url for url, _ in calls)
    assert calls[0][1]["json"]["constraint_results"][0]["is_valid"] is False


def test_retry_stale_parent_only_and_preserve_identity(services):
    calls, overrides, _ = services
    overrides["/bucket/chain-state"] = Mock(side_effect=[
        reply({"chain_state": {"last_hash": "a" * 64}}),
        reply({"chain_state": {"last_hash": "b" * 64}}),
    ])
    def store_and_confirm(data):
        overrides["/bucket/artifact/" + data["artifact_id"]] = lambda _: reply(data)
        return reply({"hash": "c" * 64})

    conflict = reply({"detail": "Invalid parent_hash"}, 400)
    responses = iter([lambda _: conflict, store_and_confirm])
    overrides["/bucket/artifact"] = Mock(side_effect=lambda data: next(responses)(data))

    _, trace = invoke()
    writes = [kwargs["json"] for url, kwargs in calls if url.endswith("/bucket/artifact")]
    assert [x["parent_hash"] for x in writes] == ["a" * 64, "b" * 64]
    assert writes[0]["artifact_id"] == writes[1]["artifact_id"] == trace["bucket_artifact_id"]
    assert trace["bucket_persistence"] is True


def test_bucket_read_outage_is_visible(services):
    _, overrides, _ = services
    overrides["/bucket/artifacts"] = lambda _: reply({}, 503)
    assert gateway.get("/api/v1/bucket/entries").status_code == 502
    assert gateway.post("/api/v1/bucket/replay_all").status_code == 502


@pytest.mark.parametrize("name", ["trace_id", "execution_id"])
def test_keshav_wrong_identity_denies_with_trace(services, name):
    calls, overrides, _ = services
    overrides["/api/v1/analysis/preview"] = lambda data: reply({**data, name: "other"})
    result, trace = invoke()
    assert result["enforcement_decision"] == "DENY"
    assert trace["trace_hash"] == result["trace_hash"] != "0" * 64
    assert trace["keshav_status"] == "MISMATCH"
    assert trace["execution_status"] == "FAILED"
    assert len(calls) == 1


def test_keshav_timeout_and_flow_error_do_not_reverse_execution(services, monkeypatch):
    monkeypatch.setenv("INSIGHTFLOW_TOKEN", "test-flow")
    _, overrides, _ = services
    overrides["/api/v1/analysis/preview"] = Mock(side_effect=requests.Timeout())
    overrides["/telemetry/ingest"] = lambda _: reply({"error": "unavailable"}, 503)
    result, trace = invoke()
    assert result["enforcement_decision"] == "ALLOW"
    assert trace["keshav_status"] == "UNAVAILABLE"
    assert trace["insightflow_status"] == "UNCONFIRMED"


def test_flow_token_is_independent(services, monkeypatch):
    calls, _, _ = services
    monkeypatch.setenv("INSIGHTFLOW_TOKEN", "test-flow")
    result, trace = invoke()
    assert trace["insightflow_status"] == "SENT"
    url, kwargs = calls[-1]
    assert url == "https://example.invalid/telemetry/ingest"
    assert kwargs["headers"] == {"X-Insight-Token": "test-flow"}
    assert kwargs["json"]["event_type"] == "enforcement_decision"
    assert kwargs["json"]["decision_id"] == result["execution_id"]
    assert kwargs["json"]["decision_id"] == trace["insightflow_decision_id"]
    assert result["execution_id"] in kwargs["json"]["reason"]
    assert kwargs["json"]["decision"] == result["enforcement_decision"]
    assert trace["insightflow_audit_id"] == "audit-1"
    for field in ("execution_id", "risk_score", "confidence", "bucket_artifact_id"):
        assert kwargs["json"][field] == result[field]
    assert kwargs["json"]["trace_id"] == result["trace_hash"]
    assert not any(url.endswith(("/auth/issue", "/enforce")) for url, _ in calls)


@pytest.mark.parametrize("decision", ["ALLOW", "DENY", "ABSTAIN", "FAILED"])
def test_direct_flow_ignores_legacy_bridge_settings(services, monkeypatch, decision):
    calls, _, _ = services
    monkeypatch.setenv("INSIGHTFLOW_TOKEN", "test-token")
    monkeypatch.setenv("INSIGHT_CLIENT_SECRET", "unused")
    receipt = send_telemetry("demo-1", decision, 0.5, 1.0, "trace-1")
    assert receipt.status == "SENT"
    assert len(calls) == 1
    assert calls[0][1]["json"]["decision"] == decision
    assert "bucket_artifact_id" not in calls[0][1]["json"]


def test_production_hold_and_insecure_urls(services, monkeypatch):
    calls, _, _ = services
    monkeypatch.setenv("INSIGHTFLOW_TOKEN", "old")
    monkeypatch.delenv("INSIGHTFLOW_ENABLED")
    assert send_telemetry("id", "DENY", 0, 1, "hash").status == "DISABLED"
    monkeypatch.setenv("INSIGHTFLOW_ENABLED", "true")
    for url in ("http://example.invalid:8031", "http://example.invalid:8122"):
        monkeypatch.setenv("INSIGHTFLOW_URL", url)
        assert send_telemetry("id", "DENY", 0, 1, "hash").status == "INCOMPLETE_CONFIG"
    assert not calls


def test_readback_can_confirm_missing_hash(services):
    _, overrides, mock = services

    def write_without_hash(artifact):
        response = mock.post("/bucket/artifact", json=artifact)
        assert response.status_code == 200
        return reply({"status": "success", "artifact_id": artifact["artifact_id"]})

    overrides["/bucket/artifact"] = write_without_hash
    result, trace = invoke()
    assert result["bucket_status"] == "STORED"
    assert trace["bucket_persistence"] is True


def test_no_blind_append_when_chain_head_unavailable(services):
    calls, overrides, _ = services
    overrides["/bucket/chain-state"] = lambda _: reply({}, 503)
    _, trace = invoke()
    assert trace["bucket_status"] == "UNCONFIRMED"
    assert not any(url.endswith("/bucket/artifact") for url, _ in calls)


def test_bucket_owner_list_and_legacy_items(services):
    _, overrides, _ = services
    record = {"artifact_id": "id", "trace_id": "trace", "source_module_id": "niyantran",
              "artifact_type": "event_records", "timestamp_utc": "2026-11-24T07:44:22.217Z",
              "schema_version": "1.0.0", "parent_hash": "f" * 64, "payload": {}}
    for key in ("artifacts", "items"):
        overrides["/bucket/artifacts"] = lambda _: reply({key: [record]})
        assert ledger.get_bucket_entries() == [record]
        assert ledger.verify_all() == []


def test_denied_core_can_have_a_confirmed_record(services):
    _, overrides, _ = services
    overrides["/execute_task"] = lambda _: reply({"error": "failed"}, 500)
    result, trace = invoke()
    assert result["enforcement_decision"] == "DENY"
    assert trace["bucket_persistence"] is True
    assert ledger.get_bucket_entry(result["bucket_artifact_id"])["payload"]["decision"] == "DENY"


def test_demo_pipeline(services, monkeypatch, capsys):
    from demo_pipeline import run_end_to_end_demo

    monkeypatch.delenv("DEMO_AGENT", raising=False)
    calls, _, _ = services
    result = run_end_to_end_demo(gateway)
    tasks = [kwargs["json"] for url, kwargs in calls if url.endswith("/execute_task")]
    assert len(tasks) == 1
    assert tasks[0]["agent"] == "edumentor_agent"
    assert tasks[0]["trace_id"] == result["execution_id"]
    assert result["enforcement_decision"] == "ALLOW"
    assert result["bucket_status"] == "STORED"
    output = capsys.readouterr().out
    assert "KESHAV: CONSUMED" in output
    assert "InsightFlow: NOT_CONFIGURED" in output
    assert "Bucket status: STORED" in output


def test_lost_bucket_receipt_uses_readback_without_resubmitting(services):
    calls, overrides, mock_bucket = services

    def lose_receipt(data):
        assert mock_bucket.post("/bucket/artifact", json=data).is_success
        raise requests.ReadTimeout()

    overrides["/bucket/artifact"] = lose_receipt
    result, trace = invoke()
    assert result["bucket_status"] == "STORED"
    assert trace["bucket_persistence"]
    assert sum(url.endswith("/bucket/artifact") for url, _ in calls) == 1


@pytest.mark.parametrize("body", [
    {"status": "error", "agent_output": {"error": "Both agents failed", "status": "500"}},
    {"status": "success", "agent_output": {"error": "failure"}},
    {"status": "success", "trace_id": "wrong"},
    {}, None,
])
def test_core_200_failure_is_denied_and_recorded(services, body):
    _, overrides, _ = services
    overrides["/execute_task"] = lambda _: reply(body)
    result, trace = invoke()
    assert result["enforcement_decision"] == trace["core_status"] == "DENY"
    assert result["failure_reason"]
    assert ledger.get_bucket_entry(result["bucket_artifact_id"])["payload"]["decision"] == "DENY"


def test_parent_conflict_uses_expected_head(services):
    calls, overrides, _ = services
    expected = "b" * 64
    def store_and_confirm(data):
        overrides["/bucket/artifact/" + data["artifact_id"]] = lambda _: reply(data)
        return reply({"hash": "c" * 64})

    conflict = reply({"detail": f"Invalid parent_hash. Expected: {expected}, Got: stale"}, 400)
    responses = iter([lambda _: conflict, store_and_confirm])
    overrides["/bucket/artifact"] = Mock(side_effect=lambda data: next(responses)(data))

    result, _ = invoke()
    assert result["bucket_status"] == "STORED"
    assert sum(url.endswith("/bucket/chain-state") for url, _ in calls) == 1
    assert overrides["/bucket/artifact"].call_args.args[0]["parent_hash"] == expected


def test_offline_demo(monkeypatch, capsys):
    from demo_pipeline import run_offline_demo

    result = run_offline_demo()
    assert result["enforcement_decision"] == "ALLOW"
    assert result["bucket_status"] == "STORED"
    assert result["bucket_parent_hash"] is None
    second = run_offline_demo()
    assert second["bucket_parent_hash"] == result["bucket_hash"]
    assert second["bucket_hash"] != result["bucket_hash"]
    assert gateway.get("/api/v1/niyantran/traces").json() == []
    history = gateway.get("/api/v1/niyantran/traces?include_offline=true").json()
    assert [row["execution_id"] for row in history] == [second["execution_id"], result["execution_id"]]
    assert all(row["run_mode"] == "OFFLINE_DEMO" for row in history)
    assert history[0]["bucket_parent_hash"] == history[1]["bucket_hash"]
    assert bucket.latest_hash()["artifact_count"] == 0
    assert "OFFLINE DEMO" in capsys.readouterr().out


@pytest.mark.parametrize("available", [True, False])
def test_live_demo_uses_deployed_bucket_only(services, monkeypatch, available):
    from demo_pipeline import run_simulated_demo

    calls, overrides, _ = services
    monkeypatch.setattr(ledger, "BUCKET_SERVICE_URL", "http://localhost:8001")
    if not available:
        overrides["/bucket/artifact"] = lambda _: reply({"error": "unavailable"}, 503)
    result = run_simulated_demo(live_bucket=True)
    assert [u for u, _ in calls[:2]] == [ledger.DEPLOYED_BUCKET_URL + "/bucket/chain-state",
                                     ledger.DEPLOYED_BUCKET_URL + "/bucket/artifact"]
    artifact = calls[1][1]["json"]
    assert calls[2][0] == ledger.DEPLOYED_BUCKET_URL + "/bucket/artifact/" + artifact["artifact_id"]
    assert artifact["payload"]["run_mode"] == "SIMULATED_CORE_LIVE_BUCKET"
    assert artifact["payload"]["execution_id"] == result["execution_id"]
    trace = gateway.get("/api/v1/niyantran/traces").json()[0]
    assert trace["run_mode"] == "SIMULATED_CORE_LIVE_BUCKET"
    assert trace["bucket_status"] == result["bucket_status"] == ("STORED" if available else "UNCONFIRMED")
    assert trace["bucket_persistence"] is available
    assert ledger.BUCKET_SERVICE_URL == "http://localhost:8001"


def test_pending_delivery_retries_without_core(services):
    from app.niyantran_streamer import local_database
    calls, overrides, _ = services
    overrides["/bucket/chain-state"] = lambda _: reply({}, 503)
    result, trace = invoke()
    assert trace["bucket_delivery_stage"] == "append"
    assert "503" in trace["bucket_error"]
    key = trace["bucket_delivery_id"]
    del overrides["/bucket/chain-state"]
    with local_database("panel.sqlite3") as db:
        db.execute("UPDATE deliveries SET due=0")
    assert ledger.process_pending()["artifact_id"] == key
    assert ledger.process_pending() is None
    saved = gateway.get("/api/v1/niyantran/traces").json()[0]
    assert saved["bucket_status"] == "STORED" and saved["bucket_artifact_id"] == key
    assert saved["bucket_persistence"] and not saved["bucket_error"]
    assert sum(url.endswith("/execute_task") for url,_ in calls) == 1
    with local_database("panel.sqlite3") as db:
        assert db.execute("SELECT body FROM deliveries WHERE id=?", (key,)).fetchone()[0] is None


def test_receipt_requires_readback_and_get_only_retry(services):
    from app.niyantran_streamer import local_database
    calls, overrides, mock_bucket = services

    def delayed(artifact):
        r = mock_bucket.post("/bucket/artifact", json=artifact)
        overrides["/bucket/artifact/" + artifact["artifact_id"]] = lambda _: reply({}, 404)
        return reply(r.json())

    overrides["/bucket/artifact"] = delayed
    result, trace = invoke()
    assert trace["bucket_status"] == "UNCONFIRMED"
    assert trace["bucket_delivery_stage"] == "verify"
    overrides.clear()
    with local_database("panel.sqlite3") as db:
        db.execute("UPDATE deliveries SET due=0")
    assert ledger.process_pending()["artifact_id"] == trace["bucket_delivery_id"]
    assert sum(url.endswith("/bucket/artifact") for url,_ in calls) == 1


def test_stale_parent_round_queues_same_identity(services, monkeypatch):
    from app.niyantran_streamer import local_database
    calls, overrides, _ = services
    monkeypatch.setattr(ledger.time, "sleep", lambda _: None)
    overrides["/bucket/artifact"] = lambda _: reply({"detail": "Invalid parent_hash"}, 409)
    result, trace = invoke()
    assert "stale parent" in trace["bucket_error"]
    assert 2 <= trace["bucket_retry_at"] - ledger.time.time() <= 11
    assert trace["bucket_delivery_stage"] == "append"
    overrides.clear()
    with local_database("panel.sqlite3") as db:
        db.execute("UPDATE deliveries SET due=0")
    stored = ledger.process_pending()
    writes = [kwargs["json"] for url, kwargs in calls if url.endswith("/bucket/artifact")]
    assert len(writes) == 4
    assert all(record["artifact_id"] == stored["artifact_id"] == result["bucket_delivery_id"] for record in writes)
    assert sum(url.endswith("/execute_task") for url,_ in calls) == 1


def test_recovery_after_interrupted_post_checks_before_resend(services):
    from app import bucket_outbox
    from app.niyantran_streamer import local_database
    calls, overrides, bucket_app = services

    def interrupted(data):
        assert bucket_app.post("/bucket/artifact", json=data).is_success
        raise SystemExit()

    overrides["/bucket/artifact"] = interrupted
    with pytest.raises(SystemExit):
        ledger.write_execution_record("interrupted", "ALLOW", 0.1, 1, "a"*64)
    assert bucket_outbox.claim(ledger.BUCKET_SERVICE_URL) is None
    with local_database("panel.sqlite3") as db:
        db.execute("UPDATE deliveries SET due=0")
    assert bucket_outbox.claim("http://another-bucket") is None
    assert ledger.process_pending()["payload"]["execution_id"] == "interrupted"
    assert sum(url.endswith("/bucket/artifact") for url,_ in calls) == 1


def test_wrong_readback_blocks_retries(services):
    calls, overrides, _ = services

    def wrong_record(data):
        overrides["/bucket/artifact/" + data["artifact_id"]] = lambda _: reply({**data, "payload": {}})
        return reply({"hash": "e" * 64})

    overrides["/bucket/artifact"] = wrong_record
    result, trace = invoke()
    assert trace["bucket_delivery_stage"] == "blocked"
    assert trace["bucket_status"] == "UNCONFIRMED"
    assert ledger.process_pending() is None
    assert sum(url.endswith("/bucket/artifact") for url,_ in calls) == 1


def test_live_demo_hands_off_to_running_worker(services):
    from app import bucket_outbox
    from app.niyantran_streamer import local_database
    from demo_pipeline import run_simulated_demo
    from unittest.mock import Mock

    calls, overrides, _ = services
    stop = Mock()
    stop.is_set.side_effect = [False, True]
    bucket_outbox.worker(stop)
    assert bucket_outbox.worker_ready(ledger.DEPLOYED_BUCKET_URL)
    assert not bucket_outbox.worker_ready("http://unrelated")
    result = run_simulated_demo(live_bucket=True)
    assert result["bucket_status"] == "PENDING"
    assert not calls
    trace = gateway.get("/api/v1/niyantran/traces").json()[0]
    assert trace["bucket_attempts"] == 0 and not trace["bucket_persistence"]
    assert not trace["bucket_active"]
    assert ledger.process_pending()["artifact_id"] == result["bucket_delivery_id"]
    saved = gateway.get("/api/v1/niyantran/traces").json()[0]
    assert saved["bucket_status"] == "STORED" and saved["bucket_persistence"]
    assert sum(url.endswith("/bucket/artifact") for url, _ in calls) == 1
    with local_database("panel.sqlite3") as db:
        db.execute("UPDATE bucket_workers SET seen=0")
    assert not bucket_outbox.worker_ready(ledger.DEPLOYED_BUCKET_URL)


def test_live_demo_flow_from_env_and_offline_isolation(services, tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("INSIGHTFLOW_URL")
    from demo_pipeline import run_simulated_demo
    calls, _, _ = services
    (tmp_path / ".env").write_text(
        "INSIGHTFLOW_TOKEN=private-test-value\nINSIGHT_CLIENT_ID=text_risk_scoring_service\n"
        "INSIGHTFLOW_URL=https://example.invalid/flow/\n", encoding="utf-8")
    services[1]["/flow/telemetry/ingest"] = lambda d: reply({"status": "ingested", "decision_id": d["decision_id"], "audit_id": "audit-2"})
    result = run_simulated_demo(live_bucket=True)
    flow = [(url, args) for url, args in calls if url.endswith("/telemetry/ingest")]
    assert len(flow) == 1
    url, args = flow[0]
    assert url == "https://example.invalid/flow/telemetry/ingest"
    assert args["headers"] == {"X-Insight-Token": "private-test-value"}
    assert args["allow_redirects"] is False
    assert args["json"]["decision_id"] == result["execution_id"]
    assert args["json"]["client_id"] == "text_risk_scoring_service"
    assert "SIMULATED_CORE_LIVE_BUCKET" in args["json"]["reason"]
    assert gateway.get("/api/v1/niyantran/traces").json()[0]["insightflow_status"] == "SENT"
    calls.clear()
    run_simulated_demo(live_bucket=False)
    assert not calls
    assert "private-test-value" not in capsys.readouterr().out


@pytest.mark.parametrize("http,body,expected", [
    (422, {}, "INVALID_PAYLOAD"),
    (200, {"status": "ingested", "decision_id": "case-1"}, "UNCONFIRMED"),
    (200, {"status": "ingested", "decision_id": "case-1", "audit_id": " "}, "UNCONFIRMED"),
    (201, {"status": "ingested", "decision_id": "case-1", "audit_id": "audit"}, "UNCONFIRMED"),
    (403, {"detail": "Invalid Ingestion Token"}, "ACCESS_DENIED"),
    (401, {}, "ACCESS_DENIED"),
    (200, {"detail": "unknown"}, "UNCONFIRMED"),
    (200, {"status": "accepted", "decision_id": "other"}, "UNCONFIRMED"),
    (200, {"success": True, "accepted": False}, "UNCONFIRMED"),
    (200, {"status": "ingested"}, "UNCONFIRMED"),
    (200, {"status": "ingested", "decision_id": "wrong"}, "UNCONFIRMED"),
])
def test_flow_receipts_and_environment_precedence(services, tmp_path, monkeypatch, http, body, expected):
    calls, overrides, _ = services
    (tmp_path / ".env").write_text("INSIGHTFLOW_TOKEN=old", encoding="utf-8")
    monkeypatch.setenv("INSIGHTFLOW_TOKEN", "replacement")
    overrides["/telemetry/ingest"] = lambda _: reply(body, http)
    result, trace = invoke()
    assert result["enforcement_decision"] == "ALLOW"
    assert trace["insightflow_status"] == expected
    assert calls[-1][1]["headers"] == {"X-Insight-Token": "replacement"}


def test_insightflow_check_does_not_dispatch_task_or_write_bucket(services, monkeypatch):
    from demo_pipeline import check_insightflow
    calls, _, _ = services
    assert check_insightflow() == "NOT_CONFIGURED"
    assert not calls
    monkeypatch.setenv("INSIGHTFLOW_TOKEN", "test-token")
    assert check_insightflow() == "SENT"
    assert [urlsplit(url).path for url, _ in calls] == ["/ready", "/telemetry/ingest", "/telemetry"]
    assert calls[-1][1]["params"]["audit_id"] == "audit-1"
    assert calls[-1][1]["headers"] == {"X-Insight-Token": "test-token"}
    url, kwargs = calls[1]
    assert url.endswith("/telemetry/ingest")
    assert UUID(kwargs["json"]["decision_id"]).version == 4
    assert "No task executed" in kwargs["json"]["reason"]


def test_flow_retries_exact_event(services, monkeypatch):
    calls, overrides, _ = services
    monkeypatch.setenv("INSIGHTFLOW_TOKEN", "fixture")
    monkeypatch.setattr("app.insight_client.time.sleep", lambda _: None)
    overrides["/telemetry/ingest"] = Mock(side_effect=[
        requests.Timeout(), reply({}, 503),
        reply({"status": "ingested", "decision_id": "demo", "audit_id": "audit"})])
    receipt = send_telemetry("demo", "ALLOW", 0.15, 1.0, "trace")
    assert receipt.audit_id == "audit"
    assert len(calls) == 3 and calls[0] == calls[1] == calls[2]


@pytest.mark.parametrize("code,status", [(403, "ACCESS_DENIED"), (409, "CONFLICT"), (422, "INVALID_PAYLOAD")])
def test_flow_permanent_errors_are_not_retried(services, monkeypatch, code, status):
    calls, overrides, _ = services
    monkeypatch.setenv("INSIGHTFLOW_TOKEN", "fixture")
    overrides["/telemetry/ingest"] = lambda _: reply({}, code)
    assert send_telemetry("demo", "DENY", 0.15, 1, "trace").status == status
    assert len(calls) == 1


def test_flow_preflight_and_no_duplicate_after_failed_lookup(services, monkeypatch):
    calls, overrides, _ = services
    monkeypatch.setenv("INSIGHTFLOW_TOKEN", "fixture")
    overrides["/ready"] = lambda _: reply({}, 503)
    assert send_telemetry("demo", "DENY", 0, 1, "trace", test_event=True).status == "NOT_READY"
    assert len(calls) == 1
    overrides.clear()
    overrides["/telemetry"] = lambda _: reply({"events": []})
    receipt = send_telemetry("demo", "DENY", 0, 1, "trace", test_event=True)
    assert receipt.status == "LOOKUP_UNCONFIRMED" and receipt.audit_id == "audit-1"
    assert sum(url.endswith("/ingest") for url, _ in calls) == 1


def test_flow_restart_replays_original_event_and_verifies(services, monkeypatch):
    from app import flow_outbox
    from app.niyantran_streamer import local_database
    calls, overrides, _ = services
    monkeypatch.setenv("INSIGHTFLOW_TOKEN", "private-token")
    monkeypatch.setattr("app.insight_client.time.sleep", lambda _: None)
    overrides["/telemetry/ingest"] = lambda _: reply({}, 503)
    result, trace = invoke()
    original = calls[-1][1]["json"].copy()
    assert trace["insightflow_retry_pending"]
    assert trace["insightflow_status"] == "UNCONFIRMED"
    with local_database("panel.sqlite3") as db:
        db.execute("UPDATE flow_jobs SET due=0")
        assert "private-token" not in str(db.execute("SELECT * FROM flow_jobs").fetchall())
    monkeypatch.setenv("INSIGHTFLOW_ENABLED", "false")
    assert flow_outbox.process_once() is None
    monkeypatch.setenv("INSIGHTFLOW_ENABLED", "true")
    monkeypatch.setenv("INSIGHTFLOW_URL", "https://other.invalid")
    assert flow_outbox.process_once() is None
    monkeypatch.setenv("INSIGHTFLOW_URL", "https://example.invalid")
    overrides.clear()
    assert flow_outbox.process_once().status == "SENT"
    assert calls[-1][1]["json"] == original
    assert flow_outbox.process_once().audit_id == "audit-1"
    assert flow_outbox.process_once() is None
    saved = gateway.get("/api/v1/niyantran/traces?limit=200").json()[0]
    assert saved["insightflow_event"] == original
    assert saved["insightflow_status"] == "SENT"
    assert saved["insightflow_lookup"] == "VERIFIED"
    assert saved["insightflow_latency_ms"] >= 0
    assert saved["insightflow_audit_id"] == "audit-1"
    assert saved["bucket_artifact_id"] == result["bucket_artifact_id"]
    assert sum(url.endswith("/execute_task") for url, _ in calls) == 1


def test_flow_worker_claim_and_failed_lookup_never_reposts(services, monkeypatch):
    from app import flow_outbox
    from app.niyantran_streamer import local_database
    calls, overrides, _ = services
    monkeypatch.setenv("INSIGHTFLOW_TOKEN", "fixture")
    monkeypatch.setattr(flow_outbox.running, "is_set", lambda: True)
    _, trace = invoke()
    assert trace["insightflow_status"] == "PENDING"
    assert not any(url.endswith("/telemetry/ingest") for url, _ in calls)
    assert flow_outbox.process_once().status == "SENT"
    event = calls[-1][1]["json"]
    overrides["/telemetry"] = lambda _: reply({"events": [{**event, "audit_id": "wrong"}]})
    flow_outbox.process_once()
    pending = gateway.get("/api/v1/niyantran/traces").json()[0]
    assert pending["insightflow_lookup"] == "PENDING"
    assert "insightflow_event" not in pending
    with local_database("panel.sqlite3") as db:
        db.execute("UPDATE flow_jobs SET due=0")
    overrides["/telemetry"] = lambda _: reply({"events": [{**event, "audit_id": "audit-1"}]})
    flow_outbox.process_once()
    assert gateway.get("/api/v1/niyantran/traces").json()[0]["insightflow_lookup"] == "VERIFIED"
    assert sum(url.endswith("/telemetry/ingest") for url, _ in calls) == 1
    assert gateway.get("/api/v1/niyantran/traces?limit=201").status_code == 422
