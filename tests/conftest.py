"""Keep gateway tests independent of live execution, ledger and telemetry services."""
import pytest
import requests


@pytest.fixture(autouse=True)
def offline_gateway(monkeypatch, tmp_path):
    monkeypatch.setattr("app.insight_client.ENV_FILE", tmp_path / ".env")
    monkeypatch.setenv("INSIGHTFLOW_WORKER", "0")
    monkeypatch.setenv("BUCKET_RETRY_WORKER", "0")
    monkeypatch.setenv("RAJYA_STATE_DIR", str(tmp_path))
    monkeypatch.delenv("RAJYA_OFFLINE_DEMO", raising=False)

    def unavailable(*args, **kwargs):
        raise requests.ConnectionError("External HTTP disabled in tests")

    monkeypatch.setattr(requests.Session, "request", unavailable)
    monkeypatch.setenv("DGIC_SERVICE_URL", "")
    for name in ("INSIGHTFLOW_ENABLED", "INSIGHTFLOW_URL", "INSIGHTFLOW_TOKEN", "INSIGHT_CLIENT_SECRET", "INSIGHT_CLIENT_ID",
                 "INSIGHTBRIDGE_RESOURCE", "INSIGHTBRIDGE_ACTION"):
        monkeypatch.delenv(name, raising=False)
