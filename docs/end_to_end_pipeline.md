# SOVEREIGN CORE gateway integrations

The gateway serves `POST /api/v1/sutradhara/invoke`. The [demo](../demo_pipeline.py) submits an action and displays the gateway response and the matching trace, when available. An invocation can execute a real task. Use [the integration tests](../tests/test_gateway_integrations.py) for offline verification.

## Run the demo

Use **`python demo_pipeline.py --live-bucket`** to append a synthetic test record to the deployed Bucket at `http://163.128.209.18:8012`. This explicit mode uses the deployed URL even if the gateway has a local Bucket override. It simulates Core, KESHAV and CET, sends labelled telemetry to InsightFlow when configured, and labels the artifact payload `SIMULATED_CORE_LIVE_BUCKET`. The panel shows **Simulated Core** and **Stored in live Bucket** after confirmation. When the gateway worker is active for the same state directory and Bucket, the CLI returns `PENDING` immediately after queuing and the panel tracks delivery. This confirms queue acceptance only. Keep the gateway running. Without a worker the CLI attempts delivery inline and exits with a failure on an unconfirmed write. Pending deliveries are retained locally until the deployed Bucket confirms them. No mock Bucket fallback occurs.

Run `python demo_pipeline.py --offline` for a self-contained demo with the local gateway, simulated KESHAV, CET and Core responses, and a local SQLite demo Bucket. This mode requires `httpx` (tested with `httpx==0.27.2`). InsightFlow is disabled. No task is dispatched externally. Refresh [the panel](http://127.0.0.1:8000/panel) once after updating an existing gateway. Offline runs show **Offline demo** and **Stored locally** when confirmed. Select a row to inspect its hashes.

For a live task, start the gateway with `python run_backend.py`. In another terminal, run `python demo_pipeline.py`. The script submits a sample question to `http://127.0.0.1:8000` and prints the execution ID before waiting. Set `DEMO_GATEWAY_URL` to select a different gateway. The demo uses Core's advertised fallback `edumentor_agent` by default. Set `DEMO_AGENT` to a registered agent name if your Core deployment uses a different one.

A Core HTTP 500 containing `TaskResponse.status` and `input_value=404` means Core encountered a missing resource and failed to format its error. Check agent registration and Core logs using the execution ID. For an unconfirmed write, check the delivery stage and error in the panel. Running the demo again creates a separate execution. The gateway retries just the original artifact.

## Service configuration

The [configuration template](../.env.example) lists the defaults. Compose reads an untracked `.env`. For Uvicorn use `python -m uvicorn app.main:app --env-file .env --port 8000` or set the variables in the process environment. The demo launcher preserves existing environment variables. Restart workers after changing the deployment environment.

| Service setting | Live base URL | Operation |
|---|---|---|
| `INSIGHTCORE_URL` | http://163.128.209.18:8030 | POST `/auth/issue` for an optional Bridge authorization check |
| `INSIGHTBRIDGE_URL` | http://163.128.209.18:8029 | POST `/enforce` with the Core bearer JWT and configured resource/action |
| `INSIGHTFLOW_URL` | http://163.128.209.18:8031 | POST `/telemetry/ingest` using `X-Insight-Token` |
| `KESHAV_SERVICE_URL` | http://163.128.209.18:5003 | POST `/api/v1/analysis/preview` for analysis without a second TANTRA dispatch |
| `BUCKET_SERVICE_URL` | http://163.128.209.18:8012 | Chain state, single artifact append, lookup and paged listing |

The supplied URLs use HTTP. Use a protected network or override the URLs with TLS endpoints before transmitting credentials or private data. Keep secret values out of source, build arguments and logs. Rotate any previously committed live key.

### Insight credentials

Run `python demo_pipeline.py --check-insightflow` to send a single labelled synthetic decision without running a task or writing to Bucket. The command prints a decision ID and returns exit code zero only on a positive receipt. Use a trusted transport for ingestion credentials.

Both the running gateway and `python demo_pipeline.py --live-bucket` read Insight settings from the project root `.env` for each event. Process environment variables take precedence. For Compose, recreate the container after changing injected settings. The offline demo never sends telemetry. Simulated runs include a simulation label in the event reason.

The [InsightFlow handler](https://github.com/blackholeinfiverse74-svg/InsightCore/blob/c0790d6633284f2d1f4790116b23dd8e7a50ca79/insight-flow/main.py#L24-L57) compares the raw `X-Insight-Token` header with its own `INGESTION_TOKEN`. Use the [owner deployment notes](insightflow-owner.md) to resolve a token mismatch. The service rejects a missing ingestion token with HTTP 403. The panel reports `ACCESS_DENIED` on HTTP 401 or 403 and `UNCONFIRMED` for failed or unrecognized acknowledgements. `SENT` requires `status=ingested` and an exact decision ID match. The `decision.made` event carries a UUID. A non-UUID RAJYA execution ID maps deterministically to a UUIDv5 and remains available in the reason. The panel inspector exposes `insightflow_decision_id`. Neither the execution outcome nor Bucket persistence depends on this result.


- Supply the dedicated `INSIGHTFLOW_TOKEN` through deployment secrets. Set `INSIGHT_CLIENT_ID` to the owner-assigned identifier. The default label is `text_risk_scoring_service`. Missing Flow credentials produce `NOT_CONFIGURED` and no outbound event.
- To check permission for telemetry, configure `INSIGHT_CLIENT_SECRET`, `INSIGHTBRIDGE_RESOURCE` and `INSIGHTBRIDGE_ACTION` together using values assigned by the owner. The [client](../app/insight_client.py) requests a JWT from InsightCore and passes it only to InsightBridge. Missing parts, denied permission or a failed exchange prevent delivery. Leaving all three blank selects direct InsightFlow delivery with its dedicated token.
- InsightCore and InsightBridge leave successful response bodies unspecified in OpenAPI. The client accepts a JWT under `access_token`, `token` or `jwt`, and checks for an explicit `ALLOW` decision or `allowed=true` from Bridge. Confirm these response fields with the owner when provisioning credentials. The Bridge check applies only to telemetry. RAJYA remains responsible for action approval.

## Execution sequence

```mermaid
sequenceDiagram
    participant A as Agent
    participant G as Gateway
    participant K as KESHAV
    participant R as RAJYA
    participant C as Core
    participant B as Bucket
    participant F as InsightFlow
    A->>G: Submit action and evidence
    G->>G: Check source, hash request, ingest DGIC and compute risk
    G->>G: Derive verdict and run enforcement gate
    G->>K: Analyze risk check without dispatch
    K-->>G: Analysis with trace and execution IDs
    G->>R: Consume analysis and validate verdicts
    alt Approved
        G->>G: Mint Sarathi token, verify it and attempt CET
        G->>C: Verify token and dispatch task
        C->>B: Fetch chain head and append artifact
        B-->>C: Receipt or unconfirmed write
        C-->>G: Execution outcome and storage status
    else Rejected before Core
        G->>G: Skip task and storage
    end
    opt Flow configured and permitted
        G->>F: Send terminal decision with dedicated Flow token
    end
    G->>G: Record Niyantran state
    G-->>A: Return invocation result
```

1. Sūtradhāra verifies the registered gate and source label, converts the KSML request, and hashes the submitted action and evidence. Remote DGIC, if configured, may supply the effective evidence. A rejected snapshot returns ABSTAIN early.
2. Layer 0 combines the modified text score with the maximum context contribution. Sūtradhāra derives the preliminary decision. The enforcement gate checks the decision, execution ID and snapshot presence.
3. [KESHAV](../app/layer2_5_keshav_client.py) receives one task representing the risk check. Its constraint passes only for ALLOW. A blocked check carries the measured risk as its impact. An unavailable analysis is recorded and normal governance continues. A mismatched trace or execution ID returns DENY before Core. The gateway consumes the result locally.
4. RAJYA requires matching IDs and two ALLOW values. Only after approval does Sarathi mint its internal token. CET receives a shadow validation request. Core checks the token again before dispatch. Core must confirm success in its response body. HTTP 200 with an agent error yields DENY.
5. Core records its outcome, including a Core-side failure. Storage status is independent of the task outcome. The control plane attempts one terminal telemetry event per handled result, including earlier rejections. The event includes event type, execution ID as decision ID, client ID, verdict, risk/confidence/trace reference in the reason, and UTC timestamp.

## Bucket contract

The [adapter](../app/layer5_bucket.py) fetches `GET /bucket/chain-state` and reads `chain_state.last_hash`, with `/bucket/latest-hash` as a compatibility fallback on 404. It posts one envelope to `POST /bucket/artifact`. The owner's `{"artifacts": [...]}` structure is the response from `GET /bucket/artifacts`. Both sides support `limit`, `offset` and `trace_id`. The gateway also reads older `items` and bare lists.

Each append has a unique UUID, trace hash as `trace_id`, UTC timestamp, version `1.0.0`, source `text_risk_scoring_service`, type `event_records`, current parent hash and a payload with the original execution ID, request, snapshot and outcome. The source identifies this writer. The server computes the hash. A delivery round makes up to three append attempts on explicit parent conflicts. It uses the expected parent from the rejection when available. Every append requires a matching read by artifact ID before the panel reports storage.

### Delivery recovery

The gateway queues the envelope in `panel.sqlite3` before sending it. This file contains pending request payloads and must be protected like the Bucket. A successful read-back clears the queued payload. The panel retains the receipt. The queue is separate from the offline and mock ledgers.

Keep the gateway running with the same state directory and Bucket URL as the sender. Its background worker polls every two seconds and retries definite parent conflicts after a random 3 to 10 second delay on the first round, increasing to a maximum of 50 seconds. Other transient failures use a delay increasing from about 30 seconds to 15 minutes plus jitter. The same artifact ID and request are preserved. An interrupted worker releases its claim after five minutes. The worker never invokes Core or changes the execution verdict. Set `BUCKET_RETRY_WORKER=0` to disable automatic retries in a specific process.

- `append` retries after a head lookup failure or explicit parent conflict.
- `check` reconciles a possible write by ID. Only a definitive missing record permits another append with the same UUID. The remote service must enforce unique artifact IDs for duplicate protection.
- `verify` retries only the read after an acknowledgement.
- `blocked` retains a rejected or conflicting record for operator review. Check the indicated error before modifying the destination or credentials.
- `stored` means the deployed record matched every submitted field. An ID lookup may omit the server digest after a lost response. In this case the hash remains null.

The [mock](../mock_bucket_service.py) uses port 8001 when run directly. Set `BUCKET_SERVICE_URL=http://127.0.0.1:8001` before importing the gateway to direct Bucket calls there. It checks schema, duplicate IDs and parent order, computes a local checksum and keeps its own SQLite ledger across restarts. Other integrations still use their own configured URLs.

## Reading the dashboard

Open `/panel` on the gateway, normally port 8000 locally or 8015 through Compose. The Docker image copies the HTML file and checks that the runtime user can read it. The dashboard polls `/api/v1/niyantran/traces?include_offline=true` every three seconds for the latest 50 rows. The API excludes offline demo rows by default. The gateway retains 200 recent traces across processes and restarts. History created before this change existed only in worker memory.

The gateway and CLI use `.rajya-data/` in the repository by default. Compose bind-mounts this folder. For separate installations, point `RAJYA_STATE_DIR` at the same writable local directory and restrict access to the service accounts. The folder contains panel history (`panel.sqlite3`), offline artifacts (`offline.sqlite3`) and standalone mock artifacts (`mock.sqlite3`). Each ledger starts with a null parent. The next artifact references the last accepted hash from that ledger. Live writes always consult the shared Bucket head, even on the first run from a new machine.

| Bucket status | Meaning |
|---|---|
| `STORED` | An exact read-back confirmed the record. Only this status sets `bucket_persistence=true`. |
| `PENDING` | The live demo is queued for the gateway worker. The panel reports queue, sending and verification progress until the remote record is confirmed. |
| `UNCONFIRMED` | The chain lookup, append or receipt verification failed. A timeout can leave the result unknown. Inspect the delivery stage and last error. |
| `NOT_ATTEMPTED` | Execution stopped before Core reached the ledger. |

The response and trace include `bucket_artifact_id` for a confirmed record. The trace also includes `keshav_status` and `insightflow_status`. A successful task can have an unconfirmed record. A rejected remote task can have a stored record.

Use `GET /api/v1/bucket/entries?limit=100&offset=0` for a page, `POST /api/v1/bucket/replay/{trace_hash}` for a trace, and `POST /api/v1/bucket/replay_all?limit=100&offset=0` to check gateway records from one shared-ledger page. Advance the offset by the requested page size. A listing failure returns HTTP 502. Replay still compares a local policy result to the stored outcome. A server record without a compatible digest cannot establish local replay proof validity.
