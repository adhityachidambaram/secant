# Secant Usage & Reproducibility Declaration

- **Model Pinning:** Configured in `config/model_config.yaml` (`temperature: 0.0`, `seed: 42`).
- **Zero-Token Replay:** `python -m harness.replay --trace <path/to/reasoning_trace.json>` replays any trace deterministically with zero API calls.
- **Level 1 Scope:** `remediation_recommendation` is strictly `null`; `gate_status` always halts at `pending_human_approval`.
