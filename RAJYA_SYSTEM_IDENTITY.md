# RAJYA Validation Engine — System Identity & Architectural Registry

This document serves as the formal architectural registry card and integration specification for the **RAJYA Validation Engine**, ready to be shared with team members and cross-service stakeholders.

---

### **SYSTEM_ID**
`urn:bhiv:sovereign:rajya:v1`  
*(Canonical Ecosystem ID: `BHIV-RAJYA-CORE-V1`)*

---

### **PRODUCT_NAME**
**RAJYA Validation Engine** *(Sovereign Core / Rajya Governance Gate)*

---

### **PILLAR**
**Governance & Constitutional Policy Enforcement Pillar** *(BHIV Governance Ecosystem)*

---

### **REPOSITORY_URL**
`https://github.com/blackholeinfiverse106-creator/text-risk-scoring-service.git`

---

### **OWNER**
**Sovereign Core Governance & Policy Team / Rajaryan**  
Contact: `blackholeinfiverse106@gmail.com`

---

### **RUNTIME**
* **Base Runtime Environment:** Python 3.11-slim (Debian base) running an ASGI web application stack (FastAPI / Uvicorn).
* **Containerization:** Multi-stage production Docker image (`bhiv_rajya_core`, image tag: `bhiv/rajya-core:latest`).
* **Deployment Target:** Production Ubuntu VM at `http://163.128.209.18:8015` (Host port `8015` routed to container port `8000`).
* **Process Security:** Runs as non-root system user (`enforcement`, UID: `1000`, GID: `1000`).

---

### **DEPENDENCIES**
* **Internal Systems & Callers:**
  * **Sūtradhāra Control Plane** (`app/sutradhara_control_plane.py`): Layer 2 pipeline master orchestrator that initiates governance validation requests.
  * **Sarathi Enforcement Gate** (`app/layer1_sarathi.py`): Layer 1 token and authority provider.
  * **Enforcement Engine** (`app/layer4_enforcement.py`): Layer 4 verdict provider.
* **External Services & Data Sources:**
  * **KESHAV Analytics Engine** (`https://keshav-cia7.onrender.com`): Consumes upstream dependency and root-cause analysis output via the mock/canonical adapter.
  * **Persistent Storage / Database:** **Zero local database dependency**. RAJYA is completely stateless and deterministic in memory. Downstream audit logs and cryptographic execution seals are persisted externally to the Layer 5 Bucket Ledger API (`http://163.128.209.18:8012`).
* **Software Libraries:** Python Standard Library (`dataclasses`, `enum`, `logging`, `typing`), `pydantic>=2.0`, `fastapi`, `requests`.

---

### **INTERFACES**
* **In-Process Python APIs:**
  * `validate_execution_request(payload: Dict[str, Any]) -> tuple[RajyaValidationResult, Optional[RajyaRejection]]`: Canonical pre-execution validation gate.
  * `consume(keshav_output: Optional[Dict[str, Any]], trace_id: str) -> None`: Consumes upstream trace continuity signals.
* **HTTP REST API:**
  * `POST /api/v1/rajya/validate`: Validates incoming execution payloads against constitutional policy rules.
* **SDK Enums & Data Contracts:**
  * `RajyaValidationResult`: Enum with two deterministic states: `EXECUTION_APPROVED` or `REJECT`.
  * `RajyaRejection`: Strongly-typed dataclass containing `code` (e.g., `RAJYA_SARATHI_NOT_ALLOW`, `RAJYA_EXECUTION_ID_MISMATCH`) and human-readable `reason`.
* **Events & Observability Logs:**
  * Emits structured JSON events: `rajya_keshav_consume`, `rajya_validation_start`, `rajya_decision`, `rajya_approved`, `rajya_reject`.
* **Interfaces Consumed:**
  * Upstream payloads containing `execution_id`, `sarathi_decision`, `sarathi_execution_id`, `enforcement_verdict`, and `keshav_output`.

---

### **SECURITY**
* **Fail-Closed Governance Model:** Any missing field, null authority decision, or execution ID mismatch immediately aborts the pipeline and returns `REJECT`.
* **Execution Identity Integrity:** Strictly asserts `sarathi_execution_id == execution_id`, completely mitigating replay attacks, spoofed payloads, or token substitution.
* **Trace Continuity Guard:** Compares upstream KESHAV `trace_id` against the active pipeline trace hash; breaks execution if trace continuity is compromised.
* **Dual-Authority Pre-Condition:** Requires both Sarathi Decision == `ALLOW` AND Enforcement Verdict == `ALLOW` before granting `EXECUTION_APPROVED`.
* **Strict Non-Authority Boundary (BCAB Compliant):**
  * RAJYA **NEVER** executes actions (Core's domain).
  * RAJYA **NEVER** mints tokens (Sarathi's domain).
  * RAJYA **NEVER** computes raw risk or NLP intelligence (Intelligence domain).
  * RAJYA **NEVER** writes directly to persistent ledgers (Bucket's domain).

---

### **EVIDENCE**
1. **Automated Test Validation:**
   * `tests/test_rajya_failure_cases.py`: 100% test pass rate confirming that missing authority, Sarathi DENY, Enforcement DENY, and execution ID mismatches fail closed at RAJYA and never fire Core.
   * `tests/test_sarathi_enforcement_gate.py`: Confirms Sarathi can only mint tokens when RAJYA returns `EXECUTION_APPROVED`.
2. **Container Build & Production VM Deployment:**
   * Production Docker image `bhiv/rajya-core:latest` deployed and running on VM `163.128.209.18:8015`.
3. **Traceable Audit Telemetry:**
   * Every validation emits machine-readable JSON logs with `event_type: "rajya_decision"`, `execution_id`, and exact failure code.

---

### **READINESS**
**LIVE**  
*(Fully tested, integrated into the Sūtradhāra pipeline, and operational on the production VM).*

---

### **BLOCKER**
**None**

---

### **NEXT_ACTION**
* **Action:** Share the Sovereign Core live endpoint (`http://163.128.209.18:8015/api/v1/niyantran/traces`) and integration contract (`NIYANTRAN_INTEGRATION_CONTRACT.md`) with the Niyantran Kendra Dashboard Owner for dashboard trace stream visualization.
* **Responsible:** Niyantran Kendra Dashboard Owner & Sovereign Core Team.
