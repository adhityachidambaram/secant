# SECANT: Security-Hardened Evidence-Verified Incident Investigation Agent

---

## Page 1 — Architecture & Problem Fit

### Core Thesis
LLMs are treated as **untrusted proposers**, while a **deterministic Python harness** is the single source of truth for evidence, claims, confidence, and safety gates. Every conclusion must be backed by verbatim-quoted, SHA-256-pinned evidence or counterfactual recomputation.

### Five Connected Responsibilities
1. **Observe (`agent/observe.py`)**: Classifies the redacted alert signal into one of the failure classes (or `fallback` / false alarm).
2. **Detect & Route (`agent/router.py`)**: Loads the matching YAML playbook from `playbooks/` and initializes typed hypotheses.
3. **Investigate (`agent/investigate.py`)**: Executes read-only tools through `ReadOnlyToolProxy`, extracts typed facts via Q-LLM, and backtracks along the lineage DAG to the Earliest Divergent Node (EDN).
4. **Diagnose (`agent/diagnoser.py`)**: Renders proof-carrying `ClaimFrame`s, verifies citations, evaluates hypotheses (`harness/checks.py`), and computes deterministic confidence (`guardrails/uncertainty_checker.py`).
5. **Approval Package (`agent/gate.py`)**: Emits `approval_package.json` and `approval_package.html` with `gate_status: "pending_human_approval"` and `remediation_recommendation: null` (Level-1 compliant).

```mermaid
flowchart TD
    IN["Alert Signal (Redacted at Intake)"] --> OBS["Observe & Route (YAML Playbook)"]
    OBS -->|"False Alarm"| GATE["Human Approval Gate (Level 1)"]
    OBS -->|"Active Incident"| PLL["P-LLM Planner (No Raw Text)"]
    PLL -->|"Allowlisted Read-Only Call"| PROXY["ReadOnlyToolProxy + Manifest Lock"]
    PROXY -->|"Redacted + Injection-Flagged"| QLL["Q-LLM Extractor (No Tools)"]
    QLL -->|"Typed Facts"| EV["Evidence Store (ev-001..N)"]
    EV --> EDN["EDN Backtracking & Checks"]
    EDN -->|"Loopback (max 2) if Unclosed"| PLL
    EDN -->|"Closure Passed / Stagnation Caught"| DIAG["Proof-Carrying Claims & Confidence"]
    DIAG --> GATE
```

---

## Page 2 — Investigation Framework & Failure-Class Playbooks

### Playbook Registry (`playbooks/`)
SECANT routes incidents via declarative YAML playbooks validated by `schemas/playbook_schema.py`:
- `01_data_pipeline_failure.yaml` — Pipeline job failures
- `02_schema_contract_change.yaml` — Upstream schema/contract drift
- `03_sql_transformation_error.yaml` — SQL logic and transformation errors
- `04_gcp_service_degradation.yaml` — **Class 4: GCP service degradation / misconfiguration** (IAM, quota, API status, region health)
- `05_auth_permissions_connectivity.yaml` — Auth, secret, and connectivity failures
- `06_infra_config_change.yaml` — Infrastructure and config changes
- `07_api_rate_limit_dependency.yaml` — Rate limits and downstream dependency errors
- `08_data_quality_source_condition.yaml` — Malformed source data, and silent data errors (jobs SUCCESS, numbers wrong)
- `09_framework_app_code_defect.yaml` — Application/framework code defects
- (Removed Dec 23: `10_silent_data_corruption.yaml`. The Court tests silent errors in every class; P2 attribution runs from `p2/contracts/`. See `MERGE_MANIFEST.md` R4.)

### Unseen Classes (`fallback.yaml`)
When no specialized playbook matches, `fallback.yaml` activates with `is_fallback: true`, requiring `min_independent_sources: 3` and capping confidence at `0.40` (`C_max = 0.40`).

### Adding a New Failure Class
1. Create `playbooks/<nn>_<class_id>.yaml` with `class_id`, `name`, `description`, `detection_signals`, `min_independent_sources`, and `investigation_steps` (each with `step_id`, `tool_name`, `purpose`).
2. Update the playbook count assertion in `tests/test_playbooks.py`.
3. Run `python -m pytest tests/test_playbooks.py` to validate against `Playbook.model_validate`.

---

## Page 3 — Tools, Guardrails & Safety Rules (Rules 1–11)

- **Read-Only Tool Proxy & Manifest Lock (`tools/readonly_proxy.py`, `harness/manifest_lock.py`)**: Enforces verb allowlist (`get_`, `list_`, `fetch_`, `read_`, `search_`) and pins tool descriptors against `tools/tools_manifest.lock.json` using SHA-256.
- **Dual-LLM Privilege Split (`dual_llm/`)**:
  - **P-LLM (`dual_llm/planner.py`)**: Sees only structured playbook state and DAG IDs; never sees raw untrusted text.
  - **Q-LLM (`dual_llm/extractor.py`)**: Extracts strict-schema `ExtractedFacts` from a single redacted `EvidenceRecord`; has zero tool permissions.
- **Correlation-Preserving Redaction (`guardrails/redactor.py`)**: Redacts secrets and PII at intake and on all tool payloads using stable per-incident placeholders (`<REDACTED_KEY_1>`, `<REDACTED_EMAIL_1>`).
- **Proof-Carrying Claim Frames (`claims/renderer.py`)**: Every claim quotes a verbatim value at a JSON path in `evidence_store.json`; missing paths are marked `UNVERIFIED`.
- **Deterministic Confidence (`guardrails/uncertainty_checker.py`)**: Hand-weighted formula `C = min(cap, 0.35*citations + 0.25*sources_ratio + 0.25*refuted_share + 0.15*lineage_seen)` with caps `0.45` (incomplete evidence) and `0.40` (fallback).
- **Cycle & Stagnation Detection (`harness/cycle_detector.py`)**: Blocks repeated identical tool calls and catches `StagnationError` to return `INCONCLUSIVE`.
- **Typed `ToolFailure` Isolation**: Tool errors are recorded as typed `ToolFailure` objects and surfaced in `missing_evidence` rather than crashing or fabricating conclusions.

---

## Page 4 — Known Limits, Usage Declaration & Reproducibility

### Honest Trade-Offs & Mitigations
| Limitation | Mitigation |
|---|---|
| Keyword routing in `observe.py` | Declarative `detection_signals` in YAML playbooks + `fallback.yaml` cap (`0.40`) |
| Hand-weighted confidence is not calibrated probability | Explicit `confidence_band` (`HIGH`/`MEDIUM`/`LOW`) and fidelity/residual gates |
| Replay limited to deterministic/snapshot-backed logic | Locked read-only DuckDB snapshots (`p2/snapshot.py`) with SHA-256 verification |

### Usage Declaration & Zero-Token Replay
- **Local / Offline Mode**: Runs at `$0.00` API cost using deterministic rules and local DuckDB snapshots; optional `SECANT_LLM_PROVIDER=ollama` or Gemini via `SECANT_MODEL_ID`.
- **Offline Replay Command**:
  ```bash
  python -m harness.replay --trace outputs/sample_01_upstream_schema/reasoning_trace.json
  ```
- **Test Suite Verification**: `python -m pytest -q` (23 passed, including 8 sample bundles, Phase 1 regressions, and P2 counterfactual attribution).
