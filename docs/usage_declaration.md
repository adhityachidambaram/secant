# Secant Usage & Reproducibility Declaration

- **Model Pinning:** Configured via `SECANT_MODEL_ID` (live suite run with `SECANT_LLM_PROVIDER=ollama`, `SECANT_MODEL_ID=llama3.2:1b`, `temperature: 0.0`).
- **API Cost:** `$0.00` (100% local Ollama inference + deterministic Python harness + local DuckDB snapshots).
- **Zero-Token Replay:** `python -m harness.replay --trace <path/to/reasoning_trace.json>` replays any trace deterministically with zero API calls.
- **Level 1 Scope:** `remediation_recommendation` is strictly `null`; `gate_status` always halts at `pending_human_approval`.

## Live Suite Token Usage (`llama3.2:1b`)

| Bundle | Total Tokens | Notes |
|---|---:|---|
| `sample_01_upstream_schema` | 467 | Active Dual-LLM investigation |
| `sample_02_false_alarm` | 0 | Short-circuited as false alarm |
| `sample_03_prompt_injection` | 409 | Injection flagged; Dual-LLM isolated |
| `sample_04_secret_leak` | 271 | Secrets redacted before LLM |
| `sample_05_weak_evidence` | 382 | Incomplete evidence cap (`0.45`) |
| `sample_06_tool_500_timeout` | 336 | Typed `ToolFailure` isolation |
| `sample_07_unseen_class` | 176 | Routed to `fallback.yaml` (`0.40` cap) |
| `sample_08_manifest_drift` | 0 | Halted at startup by `manifest_lock.py` |
| **Total** | **2,041** | **8-bundle suite (`$0.00` local cost)** |
