# Secant

**Read-Only, Falsification-First Incident Intelligence & Root Cause Analysis (RCA) Agent**

Built by Team **Goofygenhacks** for the **IITM FedEx SMART Center Hackathon (Shaastra 2027)**.

## Core Architecture
Secant treats the LLM as an untrusted proposer and makes the deterministic Python harness the source of truth:
1. **Proof-Carrying Diagnosis Rendering (`claims/`)** — Claim Frames reference immutable `evidence_id`s; Python injects verbatim values.
2. **Dual-LLM Privilege Split (`dual_llm/`)** — `P-LLM` (planner) never sees raw untrusted text; `Q-LLM` (extractor) has zero tool permissions.
3. **Fail-Closed Anti-Slop Harness (`harness/`)** — SHA-256 tool manifest lock, cycle/stagnation detection, typed `ToolFailure` isolation, and zero-token snapshot replay.
4. **EDN Backtracking & Evidence-Closure Gate** — Upstream DAG backtracking and strict hypothesis closure (`OPEN | CONFIRMED | REFUTED | INCONCLUSIVE`).
5. **Correlation-Preserving Semantic Redaction** — Stable per-incident placeholders (`<REDACTED_KEY_1>`, `<REDACTED_KEY_2>`) before any LLM call.

## Quickstart
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pytest
```

## CLI Contract
```bash
python -m agent --bundle <path/to/bundle> --out <path/to/output_dir>
python -m harness.replay --trace <path/to/trace>
```
