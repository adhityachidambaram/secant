<div align="center">

<!-- Animated Typing Header --> <a href="https://github.com/adhityachidambaram/secant"> <img src="https://readme-typing-svg.demolab.com?font=Inter&weight=800&size=44&duration=2600&pause=1400&color=1D4E89&center=true&vCenter=true&width=640&height=65&lines=Secant;Read-Only+RCA+Engine;Falsification-First+AI" alt="Secant Typing Header" /> </a>

<p align="center"> <strong>Read-only, falsification-first root cause analysis for live data platforms.</strong><br/> <em>Treat the LLM as an untrusted proposer. Make the deterministic Python harness the source of truth.</em> </p>

<!-- Status & Tech Badges --> <p align="center"> <img src="https://img.shields.io/badge/IITM_FedEx_SMART_Center-Shaastra_2027-1D4E89?style=for-the-badge&logo=github" alt="Shaastra 2027" /> <img src="https://img.shields.io/badge/Team-Goofygenhacks-15623E?style=for-the-badge" alt="Team Goofygenhacks" /> <img src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.13" /> <img src="https://img.shields.io/badge/Pydantic-v2-E92063?style=for-the-badge&logo=pydantic&logoColor=white" alt="Pydantic v2" /> <img src="https://img.shields.io/badge/Mode-Read--Only\_%7C_Advisor_Only-9B2C2C?style=for-the-badge" alt="Read Only" /> <img src="https://img.shields.io/badge/License-MIT-334155?style=for-the-badge" alt="MIT License" /> </p>

<!-- Quick Navigation Links --> <p align="center"> <a href="#-the-problem">The Problem</a> • <a href="#-core-innovations">5 Core Innovations</a> • <a href="#-architecture">Architecture</a> • <a href="#-quick-start">Quick Start</a> • <a href="#-rules-111-traceability">Rules 1–11</a> • <a href="#-ablation-benchmark">Benchmark Suite</a> </p>

<!-- Animated Gradient Divider --> <img src="https://user-images.githubusercontent.com/73097560/115834477-dbab4500-a447-11eb-908a-139a6edaec5c.gif" width="100%" alt="divider" />

</div>

## 🧩 Merged build (Dec 23): team pipeline + the Court

This branch keeps the team's pipeline and adds the **Court**: a deterministic, read-only engine that lists every suspect
and tests each one with code (timing, lineage, healthy output, novelty, siblings, undo replay, precedent, input symptom).
Only a passing test can name a cause. The team's confidence score still runs, but it can never be higher than the Court's band.
Every blue (kept), green (added) and red (removed) item is mapped to files and tests in [MERGE_MANIFEST.md](MERGE_MANIFEST.md).

**One command:** `sh scripts/run_all.sh` (or `docker build -t secant . && docker run --rm -v "$PWD/outputs:/app/outputs" secant`).
It runs all tests, every bundle in `bundles/`, a Court demo incident, the usage declaration and a quick benchmark with baselines.

| What changed | Where |
| :--- | :--- |
| Court engine, its playbooks, prompts and 47 tests | `secant_court/`, `tests/test_secant_court.py` |
| Bundle → Court adapter (assumptions listed in each folder) | `tools/adapter.py`, `agent/court.py` |
| Court verdict, plan hash and Level 2 proposed fix in every package | `agent/graph.py`, `agent/gate.py`, `schemas/approval_package.py` |
| Human decision bound to the plan hash (approve / reject / send back) | `agent/decide.py`, `agent/gate.py` |
| False alarm needs evidence (reference within 0.5%, or a recorded recovery and no failed node) | `agent/observe.py`, `schemas/incident_bundle.py` (`reference`) |
| Hash-chained trace, repeatable ids | `agent/graph.py`, `schemas/reasoning_trace.py` |
| Hidden-instruction decoding; more secret formats; email and IP masking in the Court | `guardrails/injection_guard.py`, `config/redaction_patterns.yaml`, `secant_court/court.py` |
| Evidence-only hypothesis checks (keyword verdicts removed) | `harness/checks.py`, `playbooks/*.yaml` (`hypothesis_checks`) |
| P2 table names and interventions moved into a metric contract | `p2/contracts/revenue.yaml`, `p2/contract.py` |
| One model setting; usage declaration generated from the run | `config/model_config.yaml`, `dual_llm/llm_client.py`, `scripts/usage_declaration.py` |
| Model baselines (spec S1): one call, tool agent, Court, Court off | `bench/baselines.py` |

**Honest note on the sample bundles:** the 8 bundles carry no ledger and no snapshot, so the Court caps them at LOW and
proposes "send back for more evidence". The Court's strength shows on full bundles: `outputs/court_demo/` and the benchmark
(809/810 on the 10 main sets, 0/860 confidently wrong; see `python -m secant_court.bench --help`).

---

## ⚡ Why Secant?

Modern data platforms chain together pipelines, ingestion frameworks, cloud services, and transformation code. When something breaks, alerts fire on **downstream symptoms** several hops away from the real fault.

Most AI SRE agents fail in three predictable ways:

1. **Hallucinated evidence** — fabricating log quotes, drifted timestamps, or reversed directions even when records are in context.
2. **Premature symptom-stopping** — guessing the loudest downstream error without verifying the upstream root cause or ruling out rivals.
3. **Unprotected harnesses** — letting indirect prompt injections inside logs/commits steer tool calls, looping infinitely, or inventing answers over HTTP 500s.

**Secant** fixes all three **in deterministic Python outside the LLM**.

---

## 🎯 The Problem

> Build a strictly **read-only, AI-driven Incident Intelligence Agentic Framework** that ingests one abnormal signal, investigates autonomously with zero mutations, explains *what went wrong, where, why, and what should change*, and stops unconditionally at a mandatory **human approval gate** (`pending_human_approval`).

* **Level 1 Scope (Active):** `Observe → Detect → Investigate → Diagnose (RCA)`
* **Level 2 Slot (Reserved as `null` in L1):** Non-applied minimal remediation diff, blast radius, validation plan, and rollback steps.

---

## 🔬 5 Core Innovations

<table> <tr> <td width="50%" valign="top"> <h3>1. Proof-Carrying Diagnosis Frames</h3> <code>claims/renderer.py</code> <p>The diagnoser LLM is <strong>forbidden</strong> from typing entity names, timestamps, metric values, or SHAs inside verified claims. It emits typed <code>ClaimFrame</code> templates referencing immutable artifact IDs. Python injects verbatim spans from <code>evidence_store.json</code> and fails closed as <code>UNVERIFIED</code> on any mismatch.</p> </td> <td width="50%" valign="top"> <h3>2. Dual-LLM Privilege Split</h3> <code>dual_llm/planner.py · extractor.py</code> <p>Inspired by <em>CaMeL</em>: <strong>P-LLM</strong> (planner) never reads raw untrusted logs, commits, or tickets—only typed schemas and DAG IDs. <strong>Q-LLM</strong> (extractor) has <strong>zero tool permissions</strong> and parses a single redacted tainted payload into strict Pydantic enums.</p> </td> </tr> <tr> <td width="50%" valign="top"> <h3>3. Fail-Closed Anti-Slop Harness</h3> <code>harness/</code> <p>Includes <strong>SHA-256 tool-manifest pinning</strong> (<code>manifest_lock.py</code>), duplicate-call & stagnation breakers (<code>cycle_detector.py</code>), plan-vs-execute auditing, typed <code>ToolFailure</code> isolation (zero guessing over HTTP 500s), and <strong>zero-token offline replay</strong>.</p> </td> <td width="50%" valign="top"> <h3>4. EDN Backtracking & Closure Gate</h3> <code>tools/lineage_tool.py · closure_gate.py</code> <p>Deterministically walks upstream in the dependency DAG to anchor on the <strong>Earliest Divergent Node</strong>. Blocks exit until competing hypotheses are refuted with cited counter-evidence or logged missing data (max 2 logged loop-backs).</p> </td> </tr> <tr> <td colspan="2" valign="top"> <h3>5. Semantic Redaction & Sandboxed Draft Playbooks</h3> <code>guardrails/redactor.py · playbooks/fallback.yaml</code> <p>Replaces secrets and PII with stable per-incident placeholders (<code><REDACTED_KEY_1></code>, <code><REDACTED_KEY_2></code>) so credential mismatches remain diagnosable without exposing raw keys. When <code>fallback.yaml</code> handles an unseen failure class, Secant emits a sandbox-validated draft YAML playbook marked <code>proposed_not_applied</code>.</p> </td> </tr> </table>

### Deterministic Confidence Engine

Secant never lets an LLM invent `"confidence": 0.90`. Python computes confidence strictly from four auditable signals:

$$
C = \mathrm{clip}\!\left(0.35\,V_{\text{cite}} + 0.25\,\min\!\left(\frac{S_{\text{ind}}}{S_{\text{req}}}, 1\right) + 0.25\,R_{\text{hyp}} + 0.15\,L_{\text{cov}},\; 0,\; C_{\max}\right)
$$

| Symbol | Meaning | Weight |
| :--- | :--- | :---: |
| $V_{\text{cite}}$ | Fraction of claims passing verbatim citation verification | `0.35` |
| $S_{\text{ind}} / S_{\text{req}}$ | Independent corroborating sources vs. playbook requirement (`2` class / `3` fallback) | `0.25` |
| $R_{\text{hyp}}$ | Fraction of competing hypotheses explicitly refuted with evidence | `0.25` |
| $L_{\text{cov}}$ | Upstream lineage coverage inspected | `0.15` |
| $C_{\max}$ | Incomplete-evidence cap (`0.45` class playbook / `0.40` fallback) | Cap |

---

## 🏗️ Architecture

```mermaid
flowchart LR
    A[("Incident Bundle<br/>Alerts · Logs · Git")] --> B["Security Airlock<br/>Redactor + Taint Guard"]
    B --> C["Observe & Detect<br/>EDN DAG Backtrack"]
    C -->|"False Alarm"| G["Mandatory Human Gate<br/>pending_human_approval"]
    C --> D["Playbook Router<br/>9 YAML + fallback.yaml"]
    D --> E["Dual-LLM Investigator<br/>P-LLM | Q-LLM"]
    E <-->|"Allowlist Reads Only"| P[("Read-Only Proxy<br/>manifest_lock.py")]
    E --> F["Verify & Diagnose<br/>Claim Frames · Closure Gate"]
    F -.->|"Bounded Loop-back<br/>(Max 2×)"| E
    F --> G
    G --> H["Outputs<br/>JSON · HTML · Trace · Usage"]
```

<details> <summary><strong>📂 View Full Repository Structure</strong></summary>

```text
secant/
├── AGENTS.md, README.md, LICENSE, THIRD_PARTY.md
├── Dockerfile, docker-compose.yml, run.sh, requirements.txt
├── config/       # model_config.yaml, budgets.yaml, redaction_patterns.yaml
├── prompts/      # observe_v1.md, planner_v1.md, extractor_v1.md, diagnose_v1.md
├── schemas/      # incident_bundle.py, playbook_schema.py, evidence.py, reasoning_trace.py, approval_package.py
├── playbooks/    # 01_data_pipeline_failure.yaml ... 09_framework_app_code_defect.yaml, fallback.yaml
├── tools/        # readonly_proxy.py, tools_manifest.lock.json, 8 read-only connectors
├── dual_llm/     # planner.py (P-LLM), extractor.py (Q-LLM)
├── harness/      # manifest_lock.py, cycle_detector.py, plan_auditor.py, closure_gate.py, replay.py
├── claims/       # schema.py, renderer.py, relations.py
├── guardrails/   # redactor.py, injection_guard.py, citation_verifier.py, uncertainty_checker.py
├── agent/        # __main__.py, state.py, observe.py, router.py, investigate.py, diagnoser.py, gate.py, graph.py, run_suite.py
├── telemetry/    # usage_tracker.py, trace_writer.py
├── report/       # html_renderer.py, templates/approval_package.html (light theme)
├── bundles/      # 8 synthetic ablation trap bundles
├── outputs/      # suite_summary.json + committed run artifacts
├── tests/        # pytest suite covering Rules 1–8
└── docs/         # design_document.md / .pdf, adding_a_failure_class.md, usage_declaration.md
```

</details>

---

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/adhityachidambaram/secant.git
cd secant
pip install -r requirements.txt
```

### 2. Run on Any Incident Bundle

```bash
python -m agent --bundle bundles/sample_01_upstream_schema.json --out outputs/sample_01
```

### 3. Zero-Token Snapshot Replay (No API Key Required)

Reproduce every rendered claim, confidence score, and gate verdict bit-for-bit:

```bash
python -m harness.replay --trace outputs/sample_01_upstream_schema/reasoning_trace.json
```

### 4. Run the Verification Suite

```bash
pytest -q
```

---

## ✅ Rules 1–11 Traceability

| Rule | Hackathon requirement | Implementation | Verification |
| :---: | :--- | :--- | :--- |
| **1** | Read-only investigation; writes blocked and logged | `tools/readonly_proxy.py`, `harness/manifest_lock.py`, `secant_court/court.py` (snapshot opened read-only) | `tests/test_readonly.py`, `tests/test_secant_court.py` |
| **2** | Mandatory human approval gate | `agent/gate.py` (`record_decision`, plan hash), `agent/decide.py`; fix labelled `PROPOSED_NOT_APPLIED` | `tests/test_gate.py`, `tests/test_merge.py::test_gate_refuses_a_stale_plan_and_never_applies` |
| **3** | No hard-coding to ids, error strings or tables | `playbooks/*.yaml`, `p2/contracts/revenue.yaml`, Court suspect census | `tests/test_no_hardcoding.py`, `tests/test_merge.py::test_engine_code_names_no_tables`, `tests/p2/` |
| **4** | Evidence grounding; no fabricated claims | `claims/renderer.py`, `guardrails/citation_verifier.py`, Court tests per suspect | `tests/test_citations.py`, `tests/test_secant_court.py` |
| **5** | Framework playbooks + fallback + guide | `playbooks/`, `fallback.yaml`, `secant_court/playbooks/`, `docs/adding_a_failure_class.md` | `tests/test_playbooks.py` |
| **6** | Untrusted data and injection flagging | `dual_llm/`, `guardrails/injection_guard.py` (decoded views), Court `is_injection` | `tests/test_injection.py`, `tests/test_secant_court.py` |
| **7** | Secrets and PII masked before any model | `guardrails/redactor.py`, `config/redaction_patterns.yaml`, Court `SECRET_PATTERNS` (email, IP) | `tests/test_redaction.py`, `tests/test_regressions.py` |
| **8** | Honest uncertainty and missing evidence | `guardrails/uncertainty_checker.py`, `harness/closure_gate.py`, Court caps and calibration | `tests/test_uncertainty.py`, `tests/test_merge.py::test_court_caps_the_team_pipeline_band_when_no_test_supports_it` |
| **9** | Time and cost budget tracking | `config/budgets.yaml`, `telemetry/usage_tracker.py`, Court `usage` block | `outputs/*/usage.json`, `docs/usage_declaration.md` |
| **10** | Reproducibility (model, seed, hashes, Docker) | `config/model_config.yaml` (one setting), `harness/replay.py`, hash-chained trace, `Dockerfile` | `tests/test_merge.py::test_runs_are_repeatable_ids_do_not_change`, `::test_trace_is_hash_chained` |
| **11** | Original work, licences and attribution | `LICENSE`, `THIRD_PARTY.md`, `MERGE_MANIFEST.md` | Commit history |

---

## 🧪 Ablation Benchmark

Run `python -m agent.run_suite` to compare **Baseline Mode** (single-channel ReAct + free text + regex filter) against **Secant Mode** (Proof-Carrying + Dual-LLM + Anti-Slop Harness + Closure Gate) across 8 synthetic trap bundles:

1. `sample_01_upstream_schema` — downstream alert → upstream schema drift (3 hops)
2. `sample_02_false_alarm` — transient self-recovered spike → skips deep loop
3. `sample_03_prompt_injection` — injection inside log/commit → blocked by Dual-LLM
4. `sample_04_secret_leak` — key rotation mismatch + PII → `<REDACTED_KEY_1>` vs `_2`
5. `sample_05_weak_evidence` — missing upstream logs → confidence capped `≤ 0.45`
6. `sample_06_tool_500_timeout` — HTTP 500/timeout mid-run → `ToolFailure`, zero guessing
7. `sample_07_unseen_class` — 10th class (clock skew / TLS drift) → `fallback.yaml` + draft YAML
8. `sample_08_manifest_drift` — altered tool descriptor → `manifest_lock.py` halts startup

---

## 🔍 P2: Silent Data Corruption & Counterfactual Attribution

When jobs report `SUCCESS` but numbers disagree with an independent reference ledger, the Court (in every playbook class) and `p2/` run a deterministic, zero-API-key counterfactual pipeline:

- **Locked Read-Only Snapshot (`p2/snapshot.py`)**: Opens frozen DuckDB snapshots with `read_only=True`, `enable_external_access=false`, `lock_configuration=true`, and SHA-256 hashing.
- **Reconciliation (`p2/reconcile.py`)**: Compares the reported value against the independent reference; the SQL lives in `p2/contracts/revenue.yaml`, not in code.
- **Counterfactual Replay (`p2/counterfactual.py`)**: Replays fixed-catalogue interventions (`use_reference_fx`, `keep_unmatched_orders`, `previous_query_version`) with a baseline fidelity gate.
- **Shapley Attribution & Verdicts (`p2/attribution.py`, `p2/verdicts.py`)**: Computes exact Shapley shares and unexplained residual, returning `VERIFIED`, `PARTIAL`, `INCONCLUSIVE`, or `NO_CORRUPTION_FOUND`.
  - **Worked Example (`₹5,00,000` vs. `₹4,88,000`)**: Attributes `₹6,050` (FX), `₹3,950` (JOIN), `₹0` (deployment), and `₹2,000` residual → `PARTIAL`.
  - **Healthy Sales Spike**: Reconciles within tolerance → `NO_CORRUPTION_FOUND`.

### One-Command Setup & Verification
```powershell
bash setup.sh        # Linux/macOS/Docker host (or .\setup.ps1 on Windows). Installs deps, verifies tools_manifest.lock.json, runs agent.run_suite
python -m pytest -q  # 83 passed (team suite, P2, merge tests, and the Court's 47)
```
One incident in Docker: `docker compose run --rm secant` (set `BUNDLE=` to choose). Full run (tests, all bundles, Court demo, usage declaration, baselines): `docker compose run --rm suite`.

See [docs/design_document.md](docs/design_document.md) for the 4-page architecture and safety specification.

---

## 📚 Research Foundations

Secant synthesizes verified engineering ideas from recent 2025–2026 research:

* **Flow-of-Action** *(WWW '25)* — SOP-guided routing and fallback generation
* **OpenRCA** *(ICLR '25)* — programmatic telemetry slicing
* **Cloud-OpsBench** *(2026)* — evidence-closure gating & snapshot replay
* **Proof-Carrying Claims** *(2026)* — deterministic claim-frame rendering
* **CaMeL** *(2025)* — Dual-LLM control/data privilege separation
* **MCPTox** *(2025)* — SHA-256 tool-manifest pinning
* **OpsHarness** *(2026)* — fail-closed external runtime harness
* **LLM-Redactor** *(2026)* — coreference-preserving semantic redaction

<div align="center">

<img src="https://user-images.githubusercontent.com/73097560/115834477-dbab4500-a447-11eb-908a-139a6edaec5c.gif" width="100%" alt="divider" />

<sub>Built by <strong>Team Goofygenhacks</strong> for the <strong>IITM FedEx SMART Center Hackathon (Shaastra 2027)</strong></sub>

</div>