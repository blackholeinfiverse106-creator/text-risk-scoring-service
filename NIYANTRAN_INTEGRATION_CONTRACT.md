# NIYANTRAN KENDRA — SOVEREIGN CORE INTEGRATION CONTRACT

**Document Type:** Canonical Integration Contract  
**Service:** SOVEREIGN CORE<br>
**Owner:** Rajaryan Verma  
**Audience:** Niyantran Kendra Dashboard Team  
**Date:** 2026-09-23  
**Status:** `LIVE`

---

## 1. What Is SOVEREIGN CORE?

SOVEREIGN CORE is the BHIV text-risk evaluation runtime. It accepts proposed actions submitted by any registered BHIV/TANTRA participant, processes them through a multi-layer cryptographic governance pipeline (DGIC → Intelligence → RAJYA → Sarathi → Core → Bucket), and returns a deterministic verdict: `ALLOW`, `DENY`, or `ABSTAIN`.

Niyantran Kendra's role is **observational only** — it reads the execution state stream that SOVEREIGN CORE emits. It has no control authority over the enforcement pipeline.

---

## 2. Live Deployment Endpoint

```
Base URL: http://163.128.209.18:8015
```

> All endpoints listed below are relative to this base URL.

---

## 3. Endpoints for Niyantran Kendra Integration

### 3.1 Health Check
**Use this to check if SOVEREIGN CORE is alive and ready.**

```
GET /health
```

**Response (200 OK):**
```json
{
  "status": "ok",
  "service": "bhiv-enforcement-gateway"
}
```

---

### 3.2 Live Execution Trace Stream
**This is the primary endpoint for the dashboard. Poll this to get the canonical state of the last 50 executions.**

The default response excludes offline demos. The built-in panel uses `?include_offline=true` and labels simulated runs separately.

```
GET /api/v1/niyantran/traces
```

**Authentication:** None required (internal trusted network)  
**Recommended polling interval:** every 3–5 seconds

**Response (200 OK) — Array of execution state objects:**
```json
[
  {
    "execution_id": "exec-a1b2c3d4e5f6",
    "execution_status": "COMPLETED",
    "dgic_state": "KNOWN",
    "risk_score": 0.15,
    "confidence": 0.98,
    "rajya_verdict": "EXECUTION_APPROVED",
    "sarathi_status": "VALID",
    "core_status": "ALLOW",
    "bucket_persistence": true,
    "bucket_status": "STORED",
    "bucket_artifact_id": "892651a1-d6e9-4318-9d28-87dabeb14a61",
    "insightflow_status": "SENT",
    "insightflow_audit_id": "df183a86-83e9-4499-bd28-d453b0e64c43",
    "keshav_status": "CONSUMED",
    "failure_reason": null,
    "trace_hash": "baecfe00bacf96a1b1cfa52707db79d06354f77b7b0d2d0e78d928cd647fc566"
  },
  {
    "execution_id": "exec-9f8e7d6c5b4a",
    "execution_status": "FAILED",
    "dgic_state": "AMBIGUOUS",
    "risk_score": 0.0,
    "confidence": 0.0,
    "rajya_verdict": "PENDING",
    "sarathi_status": "PENDING",
    "core_status": "PENDING",
    "bucket_persistence": false,
    "bucket_status": "NOT_ATTEMPTED",
    "bucket_artifact_id": null,
    "insightflow_status": "NOT_CONFIGURED",
    "keshav_status": "NOT_ATTEMPTED",
    "failure_reason": "DGIC snapshot rejected: DGIC_SEAL_VERIFICATION_FAILED",
    "trace_hash": "abc123..."
  }
]
```

---

### 3.3 Field Reference — Full Schema

| Field | Type | Description |
|---|---|---|
| `execution_id` | `string` | Unique ID for this execution run. Format: `exec-<hex>` or `tantra-consumer-trace-<hex>` |
| `execution_status` | `string` | `IN_PROGRESS` \| `COMPLETED` \| `FAILED` \| `CRASHED` |
| `dgic_state` | `string` | DGIC epistemic assessment: `KNOWN` \| `INFERRED` \| `AMBIGUOUS` \| `UNKNOWN` |
| `risk_score` | `float` | Risk level from `0.0` (safe) to `1.0` (critical). Null if pipeline failed early. |
| `confidence` | `float` | Confidence of the evaluation `0.0`–`1.0` |
| `rajya_verdict` | `string` | `EXECUTION_APPROVED` \| `REJECT` \| `PENDING` (if rejected before RAJYA step) |
| `sarathi_status` | `string` | `VALID` \| `PENDING` (if pipeline did not reach Sarathi minting) |
| `core_status` | `string` | `ALLOW` \| `DENY` \| `ABSTAIN` \| `PENDING` |
| `bucket_persistence` | `boolean` | True only after a matching read-back for new writes. |
| `bucket_delivery_id` | `string \| null` | Stable artifact UUID for delivery tracking, including pending writes. |
| `bucket_error` | `string \| null` | Last delivery failure, independent of the Core outcome. |
| `bucket_delivery_stage` | `string` | When available, `append`, `check`, `verify`, `blocked` or `stored`. |
| `bucket_active` | `boolean` | Whether a worker currently holds this delivery. |
| `bucket_retry_at` | `number \| null` | Earliest retry time in Unix seconds, absent during delivery. |
| `bucket_attempts` | `integer` | Number of delivery rounds when available. |
| `bucket_status` | `string` | `STORED`, `PENDING`, `UNCONFIRMED` or `NOT_ATTEMPTED`. Pending live demos have no confirmed receipt yet. A timeout can leave a write unconfirmed even when the task completed. |
| `run_mode` | `string` | `GATEWAY`, `OFFLINE_DEMO` or `SIMULATED_CORE_LIVE_BUCKET`. The latter records a simulated execution in the deployed Bucket. |
| `recorded_at` | `string` | UTC time when the gateway recorded the trace. |
| `bucket_hash` | `string \| null` | Confirmed artifact hash, when available. |
| `bucket_parent_hash` | `string \| null` | Previous hash. Null for the first stored artifact or when storage is unconfirmed. |
| `bucket_artifact_id` | `string \| null` | Unique identifier of a confirmed Bucket record. |
| `keshav_status` | `string` | `CONSUMED`, `MISMATCH`, `UNAVAILABLE` or `NOT_ATTEMPTED`. A consumed result also supplies `keshav_severity`. |
| `insightflow_decision_id` | `string` | Original RAJYA execution ID for new InsightFlow events. Check delivery status separately. |
| `insightflow_audit_id` | `string \| null` | Receipt from the separate InsightFlow audit store. |
| `insightflow_lookup` | `string` | `PENDING`, `VERIFIED` or `UNCONFIRMED` after receipt. |
| `insightflow_event` | `object` | Original event after authenticated read-back verification. |
| `insightflow_latency_ms` | `number` | Time from enqueue to receipt, including backoff. |
| `insightflow_rounds` | `integer` | Worker rounds including audit lookups. |
| `insightflow_status` | `string` | `PENDING`, `DISABLED`, `CONFLICT`, `INVALID_PAYLOAD`, `SENT`, `UNCONFIRMED`, `NOT_CONFIGURED`, `INCOMPLETE_CONFIG`, `ACCESS_DENIED` or `NOT_ATTEMPTED`. |
| `failure_reason` | `string \| null` | Structured error string on failure. `null` on `ALLOW`. |
| `trace_hash` | `string` | SHA-256 hash of the full execution state. Use for replay verification. |

---

### 3.4 Bucket Ledger Entries
**Query the immutable cryptographic ledger of all completed executions.**

```
GET /api/v1/bucket/entries
```

**Response:** Array of raw Bucket artifact objects stored in MongoDB.

---

### 3.5 Replay Verification
**Replay-verify a specific execution by its trace hash.**

```
POST /api/v1/bucket/replay/{trace_hash}
```

**Path Parameter:** `trace_hash` — the SHA-256 trace hash from a trace object  
**Response:** Replay result object with a `match: true/false` field.

---

### 3.6 Bulk Replay Verification
**Replay-verify ALL stored executions at once.**

```
POST /api/v1/bucket/replay_all
```

**Response:**
```json
{
  "total": 12,
  "passed": 11,
  "failed": 1,
  "results": [...]
}
```

---

## 4. Execution Status Lifecycle

```
IN_PROGRESS → COMPLETED (ALLOW / DENY / ABSTAIN)
           → FAILED     (DGIC seal broken, RAJYA reject, Sarathi block, etc.)
           → CRASHED    (unexpected internal error)
```

---

## 5. Verdict Semantics

| Verdict | Meaning |
|---|---|
| `ALLOW` | Action was fully approved through all governance layers. Core executed. Ledgered to Bucket. |
| `DENY` | Action was blocked by RAJYA governance, Sarathi gate, or DGIC. No execution occurred. |
| `ABSTAIN` | System could not confidently evaluate (e.g., DGIC reported UNKNOWN epistemic state). Caller must treat this conservatively as a block. |

---

## 6. Integrating Into Your Dashboard

Since SOVEREIGN CORE is not pushing events (it is a request-response service), Niyantran Kendra must **poll** the trace stream.

**Recommended integration pattern:**
```javascript
// Poll traces every 3 seconds
setInterval(async () => {
  const response = await fetch("http://163.128.209.18:8015/api/v1/niyantran/traces");
  const traces = await response.json();
  // Update your dashboard state with `traces`
}, 3000);
```

**Health watchdog:**
```javascript
// Check health every 10 seconds
setInterval(async () => {
  const response = await fetch("http://163.128.209.18:8015/health");
  const data = await response.json();
  setSystemStatus(data.status === "ok" ? "HEALTHY" : "DEGRADED");
}, 10000);
```

---

## 7. What Niyantran Kendra Should NOT Do

> [!CAUTION]
> Niyantran Kendra is strictly an **observational** control plane. The following actions are constitutionally prohibited:
> - Sending `POST /api/v1/sutradhara/invoke` to trigger executions (this is the responsibility of registered BHIV/TANTRA participants, not the dashboard).
> - Attempting to write to or replay the bucket ledger without an explicit governance token.
> - Storing enforcement verdicts in a secondary datastore that could create a parallel truth.

---

## 8. Contact

| Role | Owner |
|---|---|
| SOVEREIGN CORE Owner | Rajaryan Verma |
| Bucket Ledger VM | Shared VM (163.128.209.18) |
| Niyantran Kendra | Dashboard Team |
