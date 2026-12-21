# How SOVEREIGN CORE works

Review of `main` at `581b95f` · 19 December 2026 · [File and test index](project_inventory.md)

> This review records the baseline before the integration changes. See the [current gateway guide](end_to_end_pipeline.md) for the updated Insight, Bucket, KESHAV and dashboard behavior.

## What runs here

The repository contains **three FastAPI applications**. Docker, Compose, Render and both project launchers select the BHIV Enforcement Gateway. The gateway can score a string, combine signals, or coordinate an action that a separate service actually executes. The second app reviews tasks using a different scoring rule. The third emulates part of an older storage interface.

The most important operational distinction is between **a score, authorization, an execution result and a storage receipt**. They answer different questions. A request can clear governance, receive a remote execution error, fail its ledger write, and still return HTTP 200 with a trace that claims the write succeeded. The [observed scenarios](#observed-scenarios) show where those results separate.

| Need | Start here | Then follow |
|---|---|---|
| Run it or identify a process | [Startup and deployment](#startup-and-deployment) | [Configuration and remote calls](#configuration-and-remote-calls) |
| Integrate a client | [HTTP routes](#http-routes) | [Input and output behavior](#text-analysis) |
| Understand risk and confidence | [Text analysis](#text-analysis) | [DGIC](#dgic) and [aggregation](#combining-signals) |
| Trace an action | [Agent invocation](#agent-invocation) | [Governance and execution](#governance-and-execution) |
| Investigate a discrepancy | [Storage and replay](#storage-and-replay) | [Monitoring](#monitoring-and-user-interfaces) |
| Find separate subsystems | [Review and learning](#review-and-learning) | [Support programs](project_inventory.md#support-programs) |
| Assess reliability | [Verification](#verification) | [Priorities](#priorities) |

### System map

```mermaid
flowchart TD
  Form["Standalone scoring form"] -->|POST /analyze| GW["app.main · BHIV gateway"]
  Panel["Control panel"] -->|poll health and traces| GW
  Client["API client"] --> GW
  GW -->|text| L0["Layer 0 · keyword engine"]
  GW -->|ingest| Ingest["DGIC ingest handler"]
  Ingest --> L0
  Ingest --> Local["Layer 3 · local DGIC adapter"]
  GW -->|text or typed batch| L6["Layer 6 · aggregation and mapping"]
  L6 -->|text batch only| L0
  L6 -->|per signal| Local
  GW -->|invoke| CP["Layer 2 · Sūtradhāra"]
  CP -. optional .-> D["Remote DGIC"]
  CP --> Local
  CP --> Risk["Layer 0 · action and context risk"]
  Risk -->|action modifiers| Local
  Risk -->|score proposed action| L0
  Risk --> Verdict["Control plane derives verdict"]
  Verdict --> Gate["Layer 4 · enforcement check"]
  Gate --> K["KESHAV analytics adapter"]
  K --> R["RAJYA validation"]
  R -->|approved| S["Layer 1 · Sarathi token"]
  GW -->|standalone validation| R
  S --> C["Layer 7 · CET shadow check"]
  C --> Core["Layer 4 · Core adapter"]
  Core --> Remote["Remote task executor"]
  Core --> B["Layer 5 · Bucket adapter"]
  GW -->|read or replay| B
  B --> DB["External Bucket"]
  B -. local testing .-> Mock["Separate mock Bucket · older contract"]
  CP --> I["Layer 6 · enforcement telemetry"]
  I --> IB["Remote InsightBridge"]
  CP --> T["Niyantran history in this worker"]
  GW -->|independent token exchange| J["Sarathi and JWT bridge"]
  Review["api.production · review API"] --> O["Review orchestrator"]
  O --> M["Local keyword stub and rule engine"]
```

The arrows show shared dependencies and data flow across multiple routes. The [invocation sequence](#agent-invocation) shows the order for a single action. Layer numbers identify responsibilities within one gateway process. There is no internal message broker, scheduled worker, model server, database migration or automatic handoff from aggregation to execution in this checkout.

- [Gateway](../app/main.py) defines 15 application paths. It calls local Python functions directly. Invocation does not send HTTP requests to the gateway's own scoring, validation or token endpoints.
- [Review API](../api/production.py) has one route on a separate ASGI app. [Mock Bucket](../mock_bucket_service.py) has three routes on another. Neither is mounted by the gateway.
- [Feedback](../feedback/) and [policy updates](../policy_engine/) are libraries. They have no live ingestion route or background loop.
- The [inventory](project_inventory.md) maps the 374 tracked files outside the npm dependency directory, including 162 Python files with 22,020 lines, 149 Markdown documents and 18 tracked bytecode caches. The 685 tracked files under `node_modules/` are grouped as vendored dependencies. No individual third-party source audit was performed.

## Startup and deployment

### Local operation

From the repository root in Windows PowerShell, the following starts the gateway on loopback. These commands use a dedicated environment. The test client is an extra dependency for in-process checks.

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt httpx==0.27.2
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, these two requests stay within the local service.

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/health
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/analyze -ContentType application/json -Body '{"text":"fraud fraud"}'
```

Open `/docs` for Swagger, `/redoc` for ReDoc, `/openapi.json` for the generated schema or `/panel` for the trace viewer. There is no homepage route. **Starting locally leaves external defaults active.** Agent invocation, Bucket reads, replay and several test programs can reach remote systems. Use isolated test doubles for those flows. Setting only a local Bucket URL does not isolate execution or telemetry.

| Entrypoint | How it operates |
|---|---|
| [app/main.py](../app/main.py#L26) | Imports schemas and adapters, initializes the JWT module, installs a JSON stream handler on the root logger at INFO, creates FastAPI, enables wildcard CORS and registers routes. No dependency readiness checks run on boot. |
| [start_project.py](../start_project.py) | Starts the current Python interpreter with Uvicorn reload on port 8000, polls localhost health for about 15 seconds and opens the panel. Waits for the child and terminates it on Ctrl+C. |
| [run_backend.py](../run_backend.py) | Sets six live integration URLs unconditionally and starts `venv\Scripts\python.exe` on port 8000. It expects the directory name `venv` and runs at import time. |
| [scripts/start.sh](../scripts/start.sh) | Bash uses strict mode and `exec` so Uvicorn receives process signals. Defaults are host `0.0.0.0`, port 8000, one worker and log level info. `PORT` precedes `GATEWAY_PORT`, and `WORKERS` precedes `GATEWAY_WORKERS`. |
| [api/production.py](../api/production.py) | Start separately with `python -m uvicorn api.production:app --host 127.0.0.1 --port 8002` in the environment. Port 8002 is an example chosen to avoid collisions. |
| [mock_bucket_service.py](../mock_bucket_service.py) | Running this file directly starts Uvicorn at 127.0.0.1 on port 8001. Its list lives in process memory. See [contract differences](#mock-bucket-compatibility) before relying on it. |

[requirements.txt](../requirements.txt) pins FastAPI 0.115.8, Uvicorn 0.34.0, Pydantic 2.13.3 with core 2.46.3, Requests 2.34.2, cryptography 49.0.0 and PyJWT 2.10.1, plus settings, dotenv and test packages. The gateway reads environment variables through `os.environ`. No explicit `load_dotenv()` or settings model loads a local file for the plain Uvicorn command. Compose supplies its own `.env` handling.

[requirements-dev.txt](../requirements-dev.txt) includes the main file, then pins pytest 8.3.3 against its 9.0.3 pin. The main file omits HTTPX, which FastAPI's TestClient needs. Python 3.12.7 was used for this review. Docker and Render target 3.11. The CET helper uses `datetime.UTC`, so the README's 3.10 minimum does not cover that path. [package.json](../package.json) declares only the npm package `requirements`. The [lockfile](../package-lock.json) contains 73 non-root package paths. The static pages use browser JavaScript directly and no npm build step appears in deployment.

### Containers and release workflow

1. The [Dockerfile](../Dockerfile) builds dependencies into a prefix on Python 3.11 slim, then copies them into a runtime image with curl. It copies `app/`, `policy_engine/`, `feedback/` and `scripts/`, sets ownership, makes the start script executable and runs as UID 1000. It checks `/health` on internal port 8000.
2. [Local Compose](../docker-compose.yml) builds that image. The [production template](../docker-compose.production.template.yml) pulls a tagged image and adds log rotation. Both define one service, use a bridge network, restart unless stopped, reference `.env` and publish host `GATEWAY_PORT` (8015 by default) to container 8000. No local database, mock or remote dependency is provisioned. No `.env` was present in the reviewed checkout.
3. The image sets `PORT=8000`, so the shell's first choice normally agrees with the mapping. Overriding `PORT` inside the container can break the health check and forwarding. The deployment workflow checks host port 8015 literally. Git stores the launcher with LF, while this Windows checkout had CRLF. Preserve LF for Linux image builds.
4. [GitHub Actions](../.github/workflows/cicd.yml) runs on a push to main or manual dispatch. It substitutes a short SHA, validates Compose with a stub environment, builds and pushes SHA and latest tags, then transfers the template and secret environment via SSH. The deploy job cleans the remote working directory except preserved docs and the archive, pulls the new image, starts Compose and polls health up to 12 times. It records success in release history and keeps a copy under `/var/tmp/RAJYA`.
5. A failed deploy triggers rollback using the last recorded healthy seven-character image tag. This requires existing history and an available image. The rollback reuses the current template and environment. The workflow has no pytest stage and no functional check beyond health. Its SSH setup disables host verification and its cleanup assumes a dedicated deployment directory.
6. [Render](../render.yaml) is a separate deployment option. It installs the Python requirements and invokes Uvicorn directly with the platform port. It bypasses the Docker startup script.

**Packaging gap.** [The panel route](../app/main.py#L395) reads `ui/control_panel.html` at request time. [The Docker exclusions](../.dockerignore) omit `ui/` and the Dockerfile never copies it. The source checkout served the panel successfully. The defined image lacks that file and can still pass health. The review API and its supporting modules are also absent from the image. These packaging observations come from the build definitions. No image was deployed.

## HTTP routes

The following table covers the gateway's 15 OpenAPI paths. FastAPI can reject invalid request shapes with HTTP 422 before the handlers run. Many handlers return ordinary HTTP 200 responses for business failures. Consumers need to inspect the specified body fields.

| Method and path | Handler input and observable result |
|---|---|
| [POST /analyze](../app/main.py#L40) | Text in, advisory score, confidence, band, reasons, length, safety metadata and nullable `errors` out. |
| [POST /api/v1/dgic/ingest](../app/main.py#L97) | Text plus a nested DGIC envelope. Applies local modifiers and returns `dgic_metadata`. Contract failures return `error` and `error_code`. |
| [POST /api/v1/aggregate](../app/main.py#L110) | Text/envelope pairs. Returns a mapped signal, an empty-list error or `AGGREGATION_FAILED`. |
| [POST /api/v1/aggregate/unified](../app/main.py#L131) | Typed signals with supplied scores and envelopes. Adds a summary envelope and telemetry. Failures include `UNIFIED_AGGREGATION_FAILED`. |
| [POST /api/v1/rajya/validate](../app/main.py#L184) | Checks provided verdict fields. Returns `EXECUTION_APPROVED` or `REJECT` with a code and reason. Nothing executes here. |
| [POST /api/v1/sutradhara/invoke](../app/main.py#L219) | Agent request. Returns a `MandalaInvocationResult`. Invalid registration gives 403. Internal exceptions normally become a denial body. Can trigger remote actions. |
| [GET /api/v1/bucket/entries](../app/main.py#L274) | Fetches the adapter's default page. Empty data and some retrieval failures both appear as an empty list. |
| [POST /api/v1/bucket/replay/{trace_hash}](../app/main.py#L282) | Searches that page for a trace or artifact ID. Returns replay details or 404. |
| [POST /api/v1/bucket/replay_all](../app/main.py#L293) | Returns total, passed, failed and results for the fetched page. Counts use `match`. |
| [GET /health](../app/main.py#L305) | Constant service name and status `ok`. Indicates a responding gateway. |
| [POST /sarathi/enforce](../app/main.py#L334) | Checks an internal token and optional pipeline ID. On success returns ALLOW and a bridge JWT. Missing or invalid tokens yield 403 BLOCK. |
| [GET /.well-known/jwks.json](../app/main.py#L360) | Public key set of the serving process. |
| [GET /sarathi/validate-token](../app/main.py#L365) | Token fields in query parameters and optional pipeline ID. Returns `is_valid`. Query fields can enter access logs. |
| [GET /api/v1/niyantran/traces](../app/main.py#L391) | Newest 50 invocation states from the responding worker. |
| [GET /panel](../app/main.py#L395) | Returns a self-contained monitoring page from the filesystem. |

## Text analysis

[InputSchema and OutputSchema](../app/schemas.py) define the HTTP boundary. [Contract enforcement](../app/contract_enforcement.py) checks dictionary structure and encoding and [Layer 0](../app/layer0_intelligence.py#L157) performs the scoring.

1. The handler generates a short UUID-based execution ID for logging. `InputSchema` declares only `text`. Pydantic discards extra fields by default. The ensuing dictionary validation sees only the retained fields. The helper accepts optional context and has role, action and unexpected-field checks when called directly. Those checks do not see discarded HTTP fields. This differs from the [v3 contract](contracts/contracts-v3.md).
2. The engine strips surrounding whitespace, lowercases, rejects an empty result and truncates normalized text beyond 5,000 characters. Truncation adds a reason. This processing limit does not cap incoming HTTP body size.
3. It searches 181 keyword entries representing 177 distinct strings. Patterns escape literal text and use word boundaries. Each entry contributes at most once per category. Category names are sorted and each keyword list has fixed order. Phrases may overlap with shorter terms. The ten groups are abuse, cybercrime, drugs, extremism, fraud, self-harm, sexual content, threats, violence and weapons.
4. Each match contributes 0.2. Each category contributes at most 0.6. The sum is capped at 1.0. A score below 0.3 is LOW, from 0.3 to below 0.7 is MEDIUM, and at least 0.7 is HIGH.
5. Confidence starts at 1.0. With positive matches, subtract 0.3 for exactly one match, 0.2 for multiple categories and 0.2 for at most two matches. Clamp to 0–1. Risk and confidence return with two decimal places of precision. This heuristic measures the match pattern. It does not estimate a verified probability or account for negation, quotation or intent.
6. The output validator checks exact keys, score bounds, category membership, length, at most 100 reasons and fixed safety fields. `is_decision=false`, `authority="NONE"` and `actionable=false` apply to the advisory score. The API error fallback also has these fields. Always check `errors` before using a score.

| Local HTTP check | Observed response | Explanation |
|---|---|---|
| Missing text | 422 | Request validation runs first. |
| Whitespace only | 200, LOW, 0 risk, 0 confidence, `EMPTY_INPUT` | Engine error response. |
| Plain report text with reserved role in context | 200, LOW, confidence 1, no error | Extra context is discarded at the HTTP boundary. |
| `fraud fraud` | 0.2, LOW, confidence 0.5 | Repetition of the same entry adds nothing. |
| `bomb` | 0.4, MEDIUM, confidence 0.6 | One match each in violence and weapons. |
| `kill murder attack scam` | 0.8, HIGH, confidence 0.8 | Three violence entries plus one fraud entry. |
| 5,010 neutral characters | Processed length 5,000 | The engine truncates. |
| All dictionary entries in one string | 200, LOW, 0 risk, `EXCESSIVE_TRIGGER_REASONS` | The engine finds more reasons than the output contract accepts. The route substitutes its error response. |

Only `/analyze` follows this full input and output contract sequence. DGIC ingestion, aggregation and action scoring call lower-level functions and handle errors differently.

## DGIC

[Layer 3](../app/layer3_dgic.py) has four jobs. It validates incoming evidence, converts uncertainty into scoring rules, creates an immutable snapshot for an action and wraps aggregate results for downstream use. Its optional network client runs on the action path.

### Shapes and checks

- Ingestion and aggregation use a nested envelope with version `schema_v1`, `lineage_hash`, `envelope_hash`, a payload and optional `collapse_flag`. The [validator](../app/layer3_dgic.py#L166) checks state, numeric entropy in 0–1 excluding booleans and NaN, a boolean contradiction flag, version and 64-character hash lengths. It recomputes the envelope digest over the version, lineage reference and sorted JSON for the three payload fields. It rejects forced collapse of AMBIGUOUS evidence. It does not recompute the lineage reference from the accompanying text.
- Invocation uses a **flat** [DGICEpistemicStateInput](../app/enforcement_schemas.py) containing state, entropy, contradiction and both hashes. [Snapshot ingestion](../app/layer3_dgic.py#L552) creates the nested representation internally, adds a snapshot UUID and UTC time, classifies entropy and calculates a snapshot digest. Stable entropy is below 0.3, elevated is 0.3 to below 0.7, and critical starts at 0.7. Replay invokes the separate integrity check on its normal evaluation path.
- When enabled, [external evaluation](../app/layer3_dgic.py#L894) sends timestamped context signals inside `ksml_input`, with actor, action and source metadata. The outer `signals` array is empty. Signal types containing “threat” become THREAT. The adapter maps INSUFFICIENT to AMBIGUOUS and unrecognized states to UNKNOWN, calculates entropy as bounded `1 - confidence`, sets contradiction on ESCALATE and derives a local envelope from the returned execution hash. The external decision string is not itself the execution verdict.
- The aggregate response's `dgic_envelope` is an outbound summary. It has confidence, lineage, collapse state and a truth reference. It cannot be sent unchanged as either of the two input shapes.

### Effect on a score

The [adapter](../app/layer3_dgic.py#L244) selects a mode. [Modifier application](../app/layer3_dgic.py#L334) works on a deep copy. The last column uses the same HIGH example from the text table with entropy 0.5, checked through the ingestion API.

| State | Text risk | Confidence | Observed risk / confidence |
|---|---|---|---|
| KNOWN | Unchanged | Unchanged | 0.80 / 0.80 |
| INFERRED | Unchanged | Multiply by `1 - 0.4 × entropy` | 0.80 / 0.64 |
| AMBIGUOUS | Cap at 0.69 and recalculate band if capped | Multiply by 0.5 | 0.69 / 0.40 |
| UNKNOWN | Suppress risk and reasons, set LOW and `EPISTEMIC_ABSTENTION` | Zero | 0 / 0 |

A contradiction is validated as a field. It affects batch scoring through the penalty below. It does not independently reject an action. Critical entropy influences the control plane decision, even when KNOWN text scoring left confidence alone.

## Combining signals

The [text aggregator](../app/layer6_insightbridge.py#L723) and [unified aggregator](../app/layer6_insightbridge.py#L223) are separate functions. Each accepts 1–32 signals, validates the DGIC data and computes an ordered input fingerprint. The HTTP handlers also validate the supplied envelopes. The batch length bound is enforced inside the aggregators after the handler's conversions.

| Step | Text batch | Unified batch |
|---|---|---|
| Input | Each text paired with a DGIC envelope | [Typed input](../app/unified_schemas.py) with ID, signal type, base risk, base confidence and envelope |
| Base scores | Calls `analyze_text` per item | Uses supplied 0–1 scores |
| Active weight | Modified confidence | Modified confidence times signal type weight |
| Result precision | Risk and confidence rounded to two decimal places | Risk and confidence rounded to four decimal places |
| API mapping | Base InsightBridge signal | Base signal, DGIC summary and a telemetry object |

Unified type weights are 1.5 for `POLICY_VIOLATION_SIGNAL`, 1.2 for `BEHAVIOR_ANOMALY_SIGNAL`, 1.0 for `TEXT_RISK_SIGNAL` and 0.8 for `EXTERNAL_DETECTOR_SIGNAL`. These are separate from action context weights.

1. Apply the DGIC mode to each signal. Exclude abstentions from the mean. If all abstain, the internal result carries `ALL_SIGNALS_ABSTAINED` and zero scores. The mapped client signal exposes `abstention_flag`.
2. Weighted mean risk is the sum of active risk times weight divided by total active weight. If total weight is zero, use the simple mean of active risks.
3. Contradiction density is the number of flagged items divided by **all** submitted items, including abstentions. Multiply mean risk by `1 - 0.5 × density` and bound the result to 0–1. Aggregate confidence is the unweighted mean of active confidences.
4. [Mapping](../app/layer6_insightbridge.py#L881) exposes `aggregated_risk_score`, `epistemic_confidence`, flags, timestamp, source, signal ID, the first input's lineage reference, `decision=null` and `authority="NONE"`. The internal per-signal results, risk band, counts and error structure do not all appear in the public mapping.
5. The unified [DGIC summary](../app/layer3_dgic.py#L851) sets COLLAPSED if all abstain, DEGRADED for a warning or partial abstention and STABLE otherwise. The [telemetry object](../app/layer6_insightbridge.py#L1036) is built locally. Only the separate enforcement emitter sends an HTTP event. The [v4 schema](architecture/enforcement_output_contract_v4.json) disallows extra properties, so clients validating the full unified response need a schema for the two extensions.

**Worked batch.** A policy risk of 0.9 with confidence 1 has weight 1.5. A text risk of 0.3 with confidence 0.5 has weight 0.5. Both are KNOWN. The weighted mean is `(1.35 + 0.15) / 2 = 0.75`. One contradiction in two signals yields a factor of 0.75. The API returned risk **0.5625**, confidence **0.75**, contradiction true and STABLE. The warning and contradiction indicators describe different properties.

[process_for_core](../app/layer4_core.py#L224) is another Python adapter. It parses raw dictionaries into unified signals, aggregates, wraps and returns a `CoreEnforcementPayload`. The unified HTTP handler constructs its own signals. Neither path automatically calls the remote executor.

## Agent invocation

The control plane resides in [sutradhara_control_plane.py](../app/sutradhara_control_plane.py). Start at [the HTTP handler](../app/main.py#L219), then read [invoke_agent](../app/sutradhara_control_plane.py#L410), [invoke_mandala](../app/sutradhara_control_plane.py#L364) and [the internal pipeline](../app/sutradhara_control_plane.py#L124) in that order.

```mermaid
sequenceDiagram
    participant A as Agent
    participant G as Gateway
    participant S as Sūtradhāra
    participant D as DGIC
    participant R as RAJYA
    participant T as Sarathi
    participant C as Core adapter
    participant E as Remote executor
    participant B as Bucket
    A->>G: Actor, action, signals, DGIC state and source
    G->>S: KSMLInput with execution ID
    S->>S: Verify gate capability and source, hash request
    S->>D: Optional external evaluation, local snapshot check
    D-->>S: Effective evidence and scoring mode
    alt Snapshot rejected
        S-->>G: ABSTAIN and reason
    else Snapshot accepted
        S->>S: Score action, derive verdict and run enforcement check
        S->>R: Consume KESHAV output and check both verdict fields
        alt RAJYA rejects
            R-->>S: REJECT with reason
            S-->>G: DENY
        else RAJYA approves
            R-->>S: EXECUTION_APPROVED
            S->>T: Mint and validate token
            S->>S: Attempt CET shadow validation
            S->>C: Action, token, risk, original request and trace
            C->>T: Validate token again
            C->>E: POST /execute_task
            E-->>C: Response or request failure
            C->>B: Attempt execution record
            C-->>S: ALLOW or DENY with outcome
            S-->>G: Invocation result
        end
    end
    Note over S: Handled exits emit telemetry before return. The wrapper records state in finally.
    G-->>A: MandalaInvocationResult
```

### Request construction and identity

| Field | What happens |
|---|---|
| `execution_id` | Use a supplied nonempty ID or generate `exec-` plus 12 UUID hex characters. Internal models allow 1–128 characters. The control plane checks that the result preserves the ID. No local record prevents repeat dispatch of the same ID. |
| `actor` and `proposed_action` | Outer schema requires strings. [EvaluateActionRequest](../app/enforcement_schemas.py) enforces lengths 1–256 and 1–2,048 respectively. The actor is later passed as the remote agent. |
| `context_signals` | Optional, at most 50 in the internal request. Each contains an ID of 1–128 characters, a type of 1–64, a source of 1–256 and a value in 0–1. |
| `dgic_epistemic_state` | Required even with remote DGIC enabled. Supplies the fallback evidence and participates in the input hash. |
| `source_system` | One of AI_BEING, MARINE_INTELLIGENCE, AIAIC, C4S, INSIGHTBRIDGE or SOVEREIGN_CORE. The signal's own source determines how that signal is scored. |

The route converts the request into `KSMLInput` with `structured_signals` and metadata. The registry check verifies the static `enforcement_gate_v1` entry has the expected capability and NO_EXECUTION_RIGHTS. A separate enum conversion verifies the declared source. These checks describe the gate and the source label. There is no gateway dependency authenticating the caller or binding the actor to that source in this repository. Upstream infrastructure was outside the review.

The [trace calculation](../app/layer1_sarathi.py#L52) occurs before remote evidence is requested. It hashes a canonical representation of execution ID, actor, proposed action, context sorted by signal ID, supplied DGIC state and source system. Reusing equivalent inputs with a new generated ID yields a different trace. It does not include the later verdict, remote response, token, CET output or ledger receipt.

### Action scoring

[compute_intelligence](../app/layer0_intelligence.py#L305) analyzes the proposed action, modifies that text score and confidence with DGIC, then calculates context risk separately. The context function uppercases the source and looks up the literal signal type. Empty context contributes zero.

| Signal source | How the value becomes risk | Unknown type |
|---|---|---|
| [INSIGHTBRIDGE](../app/insightbridge_rules.py) | Multiply supplied intensity by 1 for security_alert, 0.8 for policy_violation, 0.7 for external_threat or 0.5 for anomaly_signal. Round to two places. | Multiply by 0.1 |
| [MARINE_INTELLIGENCE](../app/marine_rules.py) | Fixed environmental_hazard 0.85, navigation_warning 0.60, weather_anomaly 0.40 | Fixed 0.10 |
| [AIAIC](../app/aiaic_rules.py) | Fixed biosphere_critical 0.90, crop_failure_risk 0.70, soil_anomaly 0.30 | Fixed 0.10 |
| [C4S](../app/c4s_rules.py) | Fixed geopolitical_escalation 0.95, border_anomaly 0.75, strategic_recommendation 0.50 | Fixed 0.10 |
| Other sources | Use the supplied numeric value directly | Same |

Context risk is the maximum contribution. Final risk is the greater of modified text risk and context risk, rounded to two places and bounded to 0–1. Confidence still comes from the modified text result. A single fixed-weight context type can dominate the action even with a small intensity. The AMBIGUOUS text cap does not cap context.

In [demo_pipeline.py](../demo_pipeline.py), the source system is MARINE_INTELLIGENCE but the signal comes from `firewall-sensor-1`. The fallback value 0.15 applies. With the provided KNOWN evidence, the action has no keyword hits, so text risk is 0, confidence is 1 and final risk is 0.15. Approval is possible. The client prints several progress messages **before** its one invocation POST. It prints a ledger success message without obtaining a receipt. Use the actual response and storage observation to diagnose this demo.

## Governance and execution

### Who makes each decision

1. [Sūtradhāra](../app/sutradhara_control_plane.py#L95) derives the initial decision, in order. DGIC abstention yields ABSTAIN. Risk at least 0.70 yields DENY. Critical entropy yields DENY. AMBIGUOUS evidence with risk at least 0.30 yields DENY. Remaining cases yield ALLOW. No separate minimum confidence threshold is applied.
2. [Enforcement](../app/layer4_enforcement.py) requires a recognized decision, a matching execution ID and a non-null snapshot. It returns that verdict, ID and confidence. It does not score the proposal again. A missing or inconsistent input raises `EnforcementHardFailure`.
3. [KESHAV](../app/layer2_5_keshav_client.py) receives a synthetic one-task graph. [RAJYA.consume](../app/rajya_validation_engine.py#L68) logs missing output and continues. Nonempty output must carry the expected trace hash as `trace_id`. A mismatch raises an exception. Root cause and severity do not adjust risk.
4. [RAJYA](../app/rajya_validation_engine.py#L97) validates the two supplied decision fields. Both are derived from the same preliminary verdict in this pipeline. The field name `sarathi_decision` survives from the prior interface. RAJYA does not query a separate actor permissions service or evaluate independent sector policies.
5. On approval, [Sarathi](../app/layer1_sarathi.py#L126) mints an internal token and the control plane validates it. A mint or validation failure returns DENY before Core. [CET](../app/layer7_cet_validator.py) receives a synthetic TransferFunds example and may return `compiled.cet_hash`. The caller logs this value. It is absent from the Core parameters, trace digest, standard result and enforcement event.
6. [Core](../app/layer4_core.py#L28) validates the token again. On a hard block it calls the logging helper `block_execution`, attempts a DENY record and returns. With a valid token it posts the action as `input`, actor as `agent`, execution ID as `trace_id` and serialized internal token as `execution_token`. [execution_controller.py](../app/execution_controller.py) contains logging helpers. The success path uses HTTP directly.
7. Only remote HTTP 200 retains ALLOW. Other statuses and request errors become DENY with a failure reason. Core does not inspect a business success field on a 200. A timeout alone cannot establish whether the remote task ran. The “CORE EXECUTED” log also runs after caught errors. Core attempts storage and returns ID, enforcement decision, risk, confidence, trace hash and nullable failure reason.

### RAJYA rejection order

| First failing condition | Code |
|---|---|
| Initial decision missing | `RAJYA_SARATHI_AUTHORITY_MISSING` |
| Enforcement verdict missing or invalid in the function | `RAJYA_ENFORCEMENT_AUTHORITY_MISSING` |
| Sarathi ID absent or different from pipeline ID | `RAJYA_EXECUTION_ID_MISMATCH` |
| Initial decision differs from ALLOW | `RAJYA_SARATHI_NOT_ALLOW` |
| Enforcement decision differs from ALLOW | `RAJYA_ENFORCEMENT_NOT_ALLOW` |

The standalone route accepts a dictionary for the enforcement verdict. The function compares the two outer IDs. It does not independently compare an ID nested in that dictionary. See [the three sample cases](../payload_samples.json). An invocation converts RAJYA rejection into DENY and stops before token minting and storage. A valid UNKNOWN generally reaches this branch as a derived ABSTAIN. A rejected snapshot instead returns ABSTAIN earlier.

### Internal token and bridge JWT

The internal [Sarathi token](../app/layer1_sarathi.py#L91) contains an execution ID, approved RAJYA verdict, VALID status, timestamp and `signature_hash`. [Validation](../app/layer1_sarathi.py#L203) checks the expected verdict, status, optional pipeline ID and a recomputed digest. The implementation uses an unkeyed SHA-256 checksum and does not check age, replay history or a request digest. Treat this as a consistency check. It supplies no independent proof of the issuer.

The separate [JWT bridge](../app/jwt_auth.py) generates an RSA-2048 pair on module import. A successful `/sarathi/enforce` exchange signs an RS256 JWT with issuer `tantra-sarathi`, audience `tantra-bridge`, a unique ID, execution ID, verdict, issue and expiry times, and optional trace and CET references defaulting to `unknown`. Lifetime is 300 seconds. These references come from the exchange request. Normal Core dispatch uses the internal token. No gateway route requires this bridge JWT as its incoming identity.

Each worker generates its own key under the same key ID. A verifier fetching JWKS from a different worker or after a restart may see a different public key during a token's lifetime. The same-process exchange and verification succeeded in the local check.

## Configuration and remote calls

All gateway application handlers are synchronous functions. The action path performs these Requests calls sequentially within a request. A slow service can delay the caller even when its failure is tolerated.

| Setting | Default and path | Request timeout | Consequence of failure |
|---|---|---|---|
| `DGIC_SERVICE_URL` | Empty by default. Appends `/dgic/evaluate` unless the URL already ends in `/evaluate`. | 60 s | Missing URL or unsuccessful evaluation uses supplied evidence. A rejected effective snapshot returns ABSTAIN. |
| `DGIC_SESSION_ID`, `DGIC_TOKEN` | Session and token headers for external DGIC. Defaults are test placeholders. | Same call | The client's network failure path still permits local evaluation. |
| `KESHAV_SERVICE_URL` | Hosted HTTPS service, `POST /analyze` | 15 s | No usable response permits continuation. A returned, mismatched trace interrupts the path. |
| `CET_SERVICE_URL` | Hosted HTTPS service, `POST /validate` | 10 s | Missing audit hash is tolerated. |
| `CORE_SERVICE_URL` | External HTTP service on 8004, `POST /execute_task` | 10 s | Error or status other than 200 changes the result to DENY. |
| `BUCKET_SERVICE_URL` | External HTTP service on 8012, `/bucket/*`. Captured at import time. | Latest/list 5 s, single read 3 s, write 30 s per attempt | Caught write failures return no receipt. Retrieval can return empty results. |
| `INSIGHTBRIDGE_URL` | Hosted HTTPS service, `POST /api/v1/flow/events` | 5 s | Handled errors are logged and the local result is returned. |

With remote DGIC enabled, a first write requiring a chain-head read and no retry has nominal timeout values adding to 135 seconds. A parent resync and second write add another 35 seconds. This is a planning estimate. Requests timeouts are per operation and actual elapsed time varies. A single end-to-end deadline is absent. The [Tantra consumer](../scripts/tantra_consumer.py) waits only 10 seconds.

[InsightBridge emission](../app/layer6_insightbridge.py#L1081) sends execution ID, verdict, risk, confidence, trace hash and a fixed registry ID. It builds a tracing header from the execution ID and a new span ID. Arbitrary execution IDs need not be 32 hexadecimal characters after its dash removal and padding. The client contains a literal API key. Its value and validity were excluded from this review. Rotate it if real and supply its replacement from a secret store. The default Core and Bucket URLs use plain HTTP. Their payloads can contain actor, action, context, internal token or failure data. Review transport and access controls before using real data.

## Storage and replay

### Write lifecycle

[Layer 5](../app/layer5_bucket.py#L72) is an external adapter. The gateway does not normally update the tracked JSONL files.

1. Core calls `write_execution_record` after remote success, remote failure or a Core-side token block. Earlier control plane rejections never enter this function. `write_bucket_entry` is a compatibility wrapper.
2. If the module's cached parent hash is empty, the adapter requests `/bucket/latest-hash` and looks for `last_hash`. The cache is process-local. There is no lock around read, post and update. Concurrent workers or requests can submit the same parent.
3. The artifact uses execution ID as `artifact_id`, trace hash as `trace_id`, a UTC timestamp, schema 1.0.0, source module, type `truth_event`, parent hash and nested payload. The payload includes the original request and DGIC input, final decision, risk, confidence, reason, trace, stage and pipeline.
4. The adapter posts to `/bucket/artifact`. HTTP 400 containing `Invalid parent_hash` triggers one resync and retry. If the response supplies `hash` or `artifact_hash`, the adapter updates the parent and adds both keys to the returned dictionary. It does not send a locally calculated artifact hash in the initial write.
5. A caught Requests failure returns `None`. [Core](../app/layer4_core.py#L155) discards the return value. [The control plane](../app/sutradhara_control_plane.py#L350) sets `bucket_persistence=True` whenever Core returns. A checked dashboard icon therefore indicates a returned Core call. It cannot confirm durable storage.

### Mock Bucket compatibility

The included [mock](../mock_bucket_service.py) implements an in-memory list and direct lookup. These differences were reproduced with TestClient by routing the gateway adapter's Bucket calls to the mock without opening an external connection.

| Operation | Gateway expectation | Mock behavior and effect |
|---|---|---|
| Latest hash | GET `/bucket/latest-hash` returns `last_hash` | Route absent, HTTP 404. |
| Create | Server accepts the unsealed artifact and supplies a hash | Requires `artifact_hash` on input. Current request returns 422. A compatible legacy record gets status and ID only. |
| List | Adapter retains a list or `{"artifacts": [...]}` | Returns `{"items": [...]}`. The adapter discards that dictionary before the route can unpack it. One manually inserted mock record appeared as zero gateway entries. |
| Fetch by ID | GET `/bucket/artifact/{artifact_id}` | Implemented, returning the first match or 404. The trace replay route scans the list instead. |
| Persistence | External server owns chain and durability | Process memory clears on restart. There is no chain enforcement in the mock. |

### What replay proves

[verify_by_trace_hash](../app/layer5_bucket.py#L521) and [verify_all](../app/layer5_bucket.py#L506) fetch a single default page with limit 100 and offset 0. The lookup checks nested trace hash or artifact ID. It does not iterate to the next page. A read error can look like an empty ledger, a missing trace or a zero-total report.

[verify_bucket_entry](../app/layer5_bucket.py#L402) reports two independent booleans.

| Field | Calculation | Limits |
|---|---|---|
| `replay_proof_valid` | Recompute the artifact digest over sorted compact JSON excluding `artifact_hash` and compare to that field. | A separate `hash` key remains in the calculation. Server serialization and field conventions must agree. No chain-wide verification is performed. |
| `match` | Rebuild the request and compare the locally recomputed preliminary decision, risk and trace to stored values. | Does not require proof validity or compare confidence, reason, external outcome or receipt. `replay_all.passed` counts this field alone. |

[Local reevaluation](../app/layer5_bucket.py#L275) reconstructs a snapshot from the request, then uses the current intelligence code and a separate copy of the threshold rules. It does not contact remote DGIC, KESHAV, CET, Core or run a new side effect. It does not load the historical scoring version. Missing or malformed request data produces an error in the result.

Two normal sources of divergence deserve investigation before attributing a mismatch to data corruption.

- **Evidence changed.** [External DGIC](../app/sutradhara_control_plane.py#L144) can replace the evidence used for scoring. The request hash, gate snapshot dictionary, [Core arguments](../app/sutradhara_control_plane.py#L339), recorded request and Niyantran label still use the submitted evidence. Replay sees that original evidence.
- **The decision and task result differ.** Remote Core can return a failure after policy approved. The ledger then contains DENY, while replay of the same preliminary rules yields ALLOW. A local replay cannot establish whether a remote task completed.

The tracked [flat ledger](../data/enforcement_bucket.jsonl) contains 47 older records, with 22 ALLOW, 15 DENY and 10 ABSTAIN. [The artifact directory](../data/artifacts/) has an empty index, empty log and a chain count of zero. The current reader expects nested artifacts from HTTP. These fixtures do not establish present service state.

## Monitoring and user interfaces

| Component | State and behavior |
|---|---|
| [Niyantran](../app/niyantran_streamer.py) | A lock protects a newest-first deque of up to 200 dictionaries. The API returns 50 by default. Each worker has separate history. A restart discards it. |
| [Invocation wrapper](../app/sutradhara_control_plane.py#L364) | Initializes stages as pending and records once in `finally`. A reason becomes FAILED, an ALLOW without a reason becomes COMPLETED and an escaping exception becomes CRASHED. Registration and other failures before this wrapper may leave no trace. |
| [Control panel](../ui/control_panel.html) | Polls health every 5 seconds and traces every 3. Click a row for the JSON state. This is polling of completed attempts, despite the stream label. Rejected paths may leave downstream stages PENDING. A CRASHED record can have null risk, yet the renderer calls `toFixed` after checking only for undefined. The RAJYA color logic expects DENY where the engine returns REJECT. Use text nodes for caller-derived values. |
| [Scoring form](../ui/index.html), [script](../ui/script.js), [styles](../ui/style.css) | A separate static page posts to the browser's `127.0.0.1:8000/analyze`, displays scores, badge and reasons, and is absent from gateway routing. Empty reasons produce a reassuring message even for error results. The script does not check `errors` or response status first. |
| [JSON logging](../app/observability.py) | Formatter includes timestamp, severity, message, logger, path and line. Optional extras are correlation ID, event type and details. Many callers supply `execution_id` and `telemetry` extras that the formatter drops. Some messages embed IDs, action text or upstream responses. |
| [InsightBridge signal registry](../app/layer6_insightbridge.py#L1175) | Lock-protected process memory stores signals by execution and providers by name. Retrieval merges local signals and provider lists and tolerates provider failures. Consumers must explicitly clear accumulated state. The normal invocation path passes request signals directly. |

### Following an incident

1. Identify the route. For text analysis check `errors`, for aggregation check `error` and `abstention_flag`, for standalone RAJYA check `status`, and for invocation read `enforcement_decision` and `failure_reason`.
2. Correlate the execution ID with the responding worker's trace. Use the request trace hash for KESHAV, CET and Bucket trace lookup. Core's field named `trace_id` carries the execution ID. A generated ID, a trace hash, an aggregate lineage and a telemetry signal ID have different meanings.
3. A RAJYA rejection explains why there is no Core record. An approved verdict and final DENY call for checking the token stage and remote response. A timeout needs independent confirmation of the task state before retry.
4. Check the actual Bucket receipt and stored record. Compare both replay flags, effective evidence, rule version and remote outcome. A zero total or a “Logged” badge alone is inconclusive.

### Determinism boundaries

For fixed inputs and code, the local text score, context lookup, decision thresholds and review rules are repeatable. Aggregation fingerprints include ordered input data, while an action trace sorts signals by ID. The public base signal ID derives from the first lineage and mapped score/flags. The unified telemetry ID uses the aggregate reference and chain of evidence. The IDs serve different scopes.

Requests can introduce UUIDs, timestamps, token issuance, snapshot IDs, new JWT keys, remote data and mutable process state. End-to-end responses and storage hashes may therefore differ between runs even when scoring is stable. The local score engine's repeatability claims have a narrower scope than the entire deployed gateway.

## Review and learning

### Parikshak review API

[POST /api/v1/review](../api/production.py#L21) accepts nonempty `task_id` and `text` plus `risk_level` defaulting to `low`. It is independent of `app.main`.

1. [Review orchestration](../task_selector/review_orchestrator.py) constructs [LocalLLMClient](../integrations/local_llm_client.py). This stub returns THREAT_DETECTED when the lowercased prompt contains `critical`, otherwise SAFE_TO_PROCEED. The stored seed is unused and no model inference takes place.
2. The orchestrator adds that label to the task dictionary. [evaluate_rules](../evaluation_engine/rule_engine.py) assigns 50 points for the literal risk level `high` and 30 for a case-insensitive substring `urgent`. It hashes sorted JSON containing the augmented input, score and evaluated flag. The label influences the hash but adds no points.
3. The result contains COMPLETED, state hash, integer score and LLM label. A local request with high risk and “critical and urgent” returned 80 and THREAT_DETECTED. The score scale here is 0, 30, 50 or 80.
4. [ErrorBoundaryMiddleware](../security/middleware.py) converts uncaught exceptions into HTTP 400 JSON with exception details. The special task ID `CRASH_ME` exercises that behavior. Schema errors remain HTTP 422. This middleware belongs only to the review API.

### Feedback and policy library

[Feedback ingestion](../feedback/feedback_ingestion.py) accepts SAFE or RISK_CONFIRMED and returns a timestamped [FeedbackEvent](../feedback/feedback_event.py) with input ID, prediction and affected category. [LearningHistory](../feedback/learning_history.py) appends events to a list, returns a copy and exposes count. It has no durable store.

[learning_step](../policy_engine/learning_loop.py) takes a [PolicyState](../policy_engine/policy_state.py) and values supplied by its caller. [Reward calculation](../policy_engine/reward_model.py) assigns +1 for confirmed HIGH, +0.5 for safe LOW, −1 for incorrect HIGH or LOW, and −0.2 otherwise. [Policy update](../policy_engine/policy_update.py) copies the weight map, starts missing categories at 0.5, adjusts by +0.05 for positive rewards or −0.05 otherwise, clamps to 0.1–1.0 and increments version and update count. The confidence multiplier is preserved.

For example, one confirmed HIGH on a new category yields 0.55. The active text scorer will still use its fixed 0.2 keyword increment. No runtime code feeds the updated policy into the gateway or review service.

## Verification

### Scope and method

The review combined a Git inventory, Python syntax and import analysis, inspection of the service code and supporting material, an isolated test run and in-process HTTP scenarios. I used copies in a temporary directory because some tests rewrite Markdown proofs. I did not run the live launchers, deployment workflow, standalone source-rewriting scripts or external load programs. No real task, storage write or telemetry event was sent. Remote service availability, authentication outside this repository, actual durability and production performance remain unverified.

| Check | Result |
|---|---|
| Syntax pass over 162 tracked Python files | 161 parse on Python 3.12.7. [tools/cross_process_test.py](../tools/cross_process_test.py#L76) has a dedented import followed by unexpected indentation on line 78. |
| Isolated dependencies | Installed `requirements.txt` plus HTTPX 0.27.2. `pip check` reported no broken requirements. |
| Default discovery in `tests/` | 470 cases across 55 modules. **469 passed, 1 failed**, with one warning. Outgoing Requests calls were intercepted, external DGIC disabled and Core success simulated. |
| Additional modules | [forbidden_usage_tests.py](../tests/forbidden_usage_tests.py) and [illegal_score_path_tests.py](../tests/illegal_score_path_tests.py) passed 10 cases selected separately using importlib mode. |
| Coverage | 1,704 of 2,136 statements across eight Python packages, about 80%. The gateway route module reached 42%, Core 63%, Bucket 75%, control plane 82%, Layer 0 93% and feedback ingestion 0%. See [module detail](project_inventory.md#production-modules). |
| API checks | Exercised all 15 gateway paths in process, the review endpoint and the mock Bucket protocol. The gateway served OpenAPI, health, panel and JWKS. The bridge issued a token verifiable within the same process. No browser rendering, production container or multi-worker tests were performed. |

[The failing assertion](../tests/test_rajya_failure_cases.py#L257) expects `execute_action` to be called once after an approval. With the remote call unavailable, the handler returned DENY. With a simulated 200 from `/execute_task`, it returned ALLOW and the local helper was called zero times. The test still observes the former implementation. Check the actual outbound request and call count with an isolated HTTP client stub.

The test directory covers keyword scoring, validation, misuse handling, repeated calls, signal algebra, DGIC snapshots, token enforcement, RAJYA, source rules, telemetry, synthetic ledger checks, policy updates and review errors. The [per-file test map](project_inventory.md#tests) distinguishes pytest modules from scripts. Several tests operate on helpers directly. [Rate limiting](../tests/test_rate_limiting.py) uses a mock limiter. [One approval test](../tests/test_core_execution_gate.py) accepts either ALLOW or remote failure. [The repeated pipeline test](../tests/test_execution_id_and_determinism.py#L277) patches the shared Requests module's POST function, which affects multiple adapters. Its passing result verifies consistency under that patch.

### Observed scenarios

These are HTTP results from local TestClient scenarios. The baseline used a daily report action, a generic sensor at 0.15, KNOWN evidence, entropy 0.1, a matching KESHAV trace, a CET response and an HTTP 200 Core stub. Bucket calls were routed to the included mock. No external system was involved. Each row changes one condition unless indicated.

| Condition | HTTP and decision | Niyantran state | Interpretation |
|---|---|---|---|
| Baseline | 200 ALLOW, risk 0.15 | COMPLETED, persistence true | Core 200. Bucket latest returned 404 and write returned 422. No record stored. |
| Sensor at 0.90 | 200 DENY, risk 0.90 | FAILED, persistence false | RAJYA rejected. No CET, Core or write. |
| Valid UNKNOWN | 200 DENY, risk 0.15 | FAILED, persistence false | Context still contributed risk. Preliminary ABSTAIN failed RAJYA's ALLOW requirement. |
| Invalid envelope digest | 200 ABSTAIN, risk 0 | FAILED, persistence false | Snapshot rejected before KESHAV. Handled exit emitted telemetry. |
| Entropy exactly 0.70 | 200 DENY, risk 0.15 | FAILED, persistence false | Critical entropy sufficed to reject. |
| Contradiction true | 200 ALLOW, risk 0.15 | COMPLETED, persistence true | No independent contradiction veto. Mock write still failed. |
| Core returns 500 | 200 DENY, risk 0.15 | FAILED, persistence true | Captured outgoing record said DENY. Local replay derived ALLOW. |
| KESHAV returns a different trace | 200 DENY, risk 0 | CRASHED, persistence false | The wrapper captured the error. The API supplied its generic denial with a zero trace hash. |
| Submitted UNKNOWN, remote stub returns KNOWN | 200 ALLOW, risk 0.15 | COMPLETED, persistence true | Local replay of the outgoing record used original UNKNOWN and derived ABSTAIN. |

On the baseline outgoing artifact, `match` was true while `replay_proof_valid` was false because the request had no server hash. This was a captured pre-storage payload. It says nothing about the hash a live Bucket server would return.

### Repeat the isolated test setup

Run this in a disposable copy of the checkout with the dependencies above. The wrapper below reproduces the test network behavior for this revision. It supplies a synthetic successful Core response, turns other Requests traffic into connection errors and permits loopback for the local event loop. Tests with their own mocks retain them.

```python
import os
import socket
import sys
import pytest
import requests

os.environ["DGIC_SERVICE_URL"] = ""

def block_remote(event, args):
    if event == "socket.connect" and args[0].family in (socket.AF_INET, socket.AF_INET6):
        if args[1][0] not in ("127.0.0.1", "::1"):
            raise OSError("offline review")

def offline_request(self, method, url, **kwargs):
    if url.endswith("/execute_task"):
        result = requests.Response()
        result.status_code = 200
        result._content = b'{"status":"ok"}'
        return result
    raise requests.exceptions.ConnectionError("offline review")

sys.addaudithook(block_remote)
requests.sessions.Session.request = offline_request
packages = ["app", "api", "evaluation_engine", "feedback", "policy_engine",
            "security", "task_selector", "integrations"]
raise SystemExit(pytest.main(["-q", "tests", "--tb=short",
                              *["--cov=" + name for name in packages]]))
```

## Supporting material and documentation drift

| Area | How to use the files |
|---|---|
| [README](../README.md), [handover](../HANDOVER.md), [review packet](../REVIEW_PACKET.md) | Product history and design intent. The README mixes advisory scoring with an earlier Sarathi-first architecture. Test counts differ across documents. The current control plane and fresh run give the applicable order and counts. |
| [End-to-end guide](end_to_end_pipeline.md) and [product context](../SOVEREIGN_CORE_PRODUCT_CONTEXT.json) | The guide places token minting before RAJYA and implies actor authorization and CET propagation. The product context gives a closer sequence, though its route catalog has 12 entries. The live code defines 15 routes. |
| [Contracts](contracts/), [architecture](architecture/) and [guides](guides/) | Useful for the evolution of the advisory API, DGIC and aggregation. Reconcile them with actual models and mappings. [API integration guide](api_integration_guide.md) shows different replay fields. The current object uses `bucket_id`, `replayed_decision`, `error` and both match flags. |
| [Review packets](../review_packets/), [proofs](proofs/) and [artifacts](artifacts/) | Historical evidence. The April [Sarathi change](../review_packets/2026-04-28_sarathi_enforcement.md) explains the shift to post-approval tokens. The 150,000-run [ledger](artifacts/replay_ledger.json) is a scoring fixture. A separate [latency report](artifacts/concurrency_benchmark_report.json) records WARNING. Performance figures from different harnesses cannot establish current HTTP capacity. |
| [Verification scripts](../scripts/) | [Deployment verification](../scripts/verify_deployment.py) checks HTTP statuses. Its RAJYA example omits authority fields and can receive HTTP 200 REJECT while passing the script. [Core proof](../scripts/core_execution_proof.py) patches removed names. [Hardening](../scripts/prove_hardening.py) patches some definitions after callers imported them and reads a missing replay attribute. [Production validation](../validate_production.py) mixes live calls with shared-module patches. |
| [Tools](../tools/) and [simulations](../tests/simulation/) | Offline experiments include concurrency, replay, failure, resource and mock consumer checks. The simulation scripts import an absent `rate_simulation_tests` package. [Process replay](../tests/true_cross_process_replay.py) expects a root worker that lives under tools. [Mock consumer](../tools/mock_insightbridge_consumer.py) needs undeclared `jsonschema` and looks for the schema in tools. [Thread check](../tools/thread_safety_proof.py#L156) references an obsolete engine path. |
| [Scratch](../scratch/), [refactor script](../scripts/refactor.py) and [chaos harness updater](../tools/update_chaos_harness.py) | One-off edits and external experiments. Some files perform writes or remote calls at module level. None is required for startup. |
| [Saved output](project_inventory.md#configuration-and-data) and [document catalog](project_inventory.md#written-material) | The demo captures contain different execution outcomes. `health.json` and `core_execution_proof.txt` are empty. Root and nested files with similar names can describe different phases. |

## Priorities

These are recommended engineering changes. This review left the application, deployment definitions and tests unchanged.

| Order | Change | How to verify it |
|---|---|---|
| 1 | Rotate any active embedded key. Require authenticated callers for execution, token exchange and sensitive reads. Use authenticated transport and issuer-backed, short-lived authorization bound to the action. Share managed JWT verification keys across workers. | Check authenticated and unauthorized requests in isolation. Verify a token across workers and across a supported key rotation. |
| 2 | Carry the actual Bucket receipt through Core and Niyantran. Distinguish skipped, failed, accepted and confirmed writes. Align the mock with the agreed server contract. | A failed write never shows Logged. A successful write is retrievable and replayable through the gateway. |
| 3 | Record effective and submitted DGIC evidence separately, rule version, initial verdict, RAJYA result and remote task outcome. Define one replay policy and return separate integrity and policy results. | Replay a changed-evidence case, remote error, missing receipt and a ledger spanning multiple pages. |
| 4 | Separate transport acceptance from remote completion. Add idempotency and explicit handling of uncertain outcomes. Define an overall timeout and a policy for optional dependencies. | Simulate a timeout after remote acceptance. Reconcile without duplicate execution. |
| 5 | Align public schemas and error handling with the promised contracts. Surface validation errors in both pages. Fix null rendering, RAJYA labels and panel packaging. | Run HTTP tests for missing fields, excess reasons, rejected actions and crashed traces. Check the built image serves the intended UI. |
| 6 | Resolve dependency pins, isolate HTTP in tests, update obsolete scripts and gate deployment on a clean build and tests. Consolidate overlapping guides and remove generated files from future source changes. | In a fresh checkout, install one coherent test environment, run the intended suite offline, then exercise a local container against agreed mocks. |
