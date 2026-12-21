<p align="center">
  <img src="docs/assets/secant_banner.svg" alt="Secant Animated Banner" width="100%" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Mode-Read--Only%20Advisor-10B981?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Tests-17%20Passed-22C55E?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Gate-pending__human__approval-F59E0B?style=for-the-badge" />
  <img src="https://img.shields.io/badge/License-MIT-6366F1?style=for-the-badge" />
</p>

---

## Architecture Flow

```mermaid
flowchart LR
    A[Alert Signal] --> B[Observe & Route]
    B -->|Playbook 01-09 / Fallback| C[Investigate: P-LLM + Q-LLM]
    C -->|ReadOnlyProxy + Redactor + InjectionGuard| D[Evidence Store]
    D --> E[Diagnose: Proof-Carrying Claims]
    E -->|Confidence + Closure Gate| F[Approval Package: pending_human_approval]
```

## Core Innovations
Secant treats the LLM as an untrusted proposer and makes the deterministic Python harness the source of truth:
1. **Proof-Carrying Diagnosis Rendering (`claims/`)** — Claim Frames reference immutable `evidence_id`s; Python injects verbatim values.
2. **Dual-LLM Privilege Split (`dual_llm/`)** — `P-LLM` (planner) never sees raw untrusted text; `Q-LLM` (extractor) has zero tool permissions; supports free local **Ollama** or **Gemini**.
3. **Fail-Closed Anti-Slop Harness (`harness/`)** — SHA-256 tool manifest lock, cycle/stagnation detection, typed `ToolFailure` isolation, and zero-token snapshot replay.
4. **EDN Backtracking & Evidence-Closure Gate** — Upstream DAG backtracking and strict hypothesis closure (`OPEN | CONFIRMED | REFUTED | INCONCLUSIVE`).
5. **Correlation-Preserving Semantic Redaction** — Stable per-incident placeholders (`<REDACTED_KEY_1>`, `<REDACTED_KEY_2>`) before any LLM call.

## Quickstart
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pytest -v
```

## CLI Contract
```bash
python -m agent --bundle <path/to/bundle> --out <path/to/output_dir>
python -m agent.run_suite
python -m scripts.demo_live
python -m harness.replay --trace <path/to/trace>
```

## Verification Screenshots
<p align="center">
  <img src="docs/screenshots/01_pytest_and_demo.png" width="48%" />
  <img src="docs/screenshots/02_replay_and_ollama.png" width="48%" />
</p>
