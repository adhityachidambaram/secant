# Usage and reproducibility

Written by `python scripts/usage_declaration.py` from `outputs/`, after `python -m agent.run_suite`.

- **Time:** the slowest of these incidents took 2.8 seconds. The limit per incident is 15 minutes, set in `config/budgets.yaml`.
- **Model:** none answered in this run, so every verdict below was computed by code. A model is optional.
- **Model setting:** `config/model_config.yaml`, now provider `gemini`, model `gemini-2.5-flash`, temperature 0, seed 42. `SECANT_LLM_PROVIDER` and `SECANT_MODEL_ID` override it. What was really used stands in every `usage.json`.
- **Who decides:** the Court, in code. A model may put a name on the list of suspects. It can't convict and it can't clear.
- **Engine:** `f6d3878a1e493de5`, Python 3.13.5, DuckDB 1.5.6, 9 playbooks, no randomness. The mark covers code, configuration and playbooks, and stands in every package under `court.run`.
- **Writes to the platform:** none. Every run ends at `pending_human_approval`.
- **Read a run again:** `python -m harness.replay --trace outputs/<incident>/reasoning_trace.json`, without any model call.
- **AI-assisted development:** AI coding assistants were used during development for boilerplate, test scaffolding, and documentation drafting. All core algorithms (counterfactual Court, replay engine, guardrails, and evaluation harness) were reviewed, tested, and verified by the team.

| Incident | Tokens | Model calls answered | Tool calls | Blocked | Seconds | Confidence |
|---|--:|--:|--:|--:|--:|---|
| `sample_01_upstream_schema` | 0 | 0 | 4 | 0 | 0.5 | LOW |
| `sample_02_false_alarm` | 0 | 0 | 0 | 0 | 0.0 | LOW |
| `sample_03_prompt_injection` | 0 | 0 | 3 | 0 | 0.0 | LOW |
| `sample_04_secret_leak` | 0 | 0 | 3 | 0 | 0.0 | LOW |
| `sample_05_weak_evidence` | 0 | 0 | 3 | 0 | 0.1 | LOW |
| `sample_06_tool_500_timeout` | 0 | 0 | 3 | 0 | 0.1 | LOW |
| `sample_07_unseen_class` | 0 | 0 | 5 | 0 | 0.0 | LOW |
| `sample_08_manifest_drift` | 0 | 0 | 0 | 0 | | stopped before any tool call: manifest drift detected for tool 'get_logs' |
| `full_01_pipeline_failure` | 0 | 0 | 5 | 0 | 2.8 | MEDIUM |
| `full_02_schema_change` | 0 | 0 | 4 | 0 | 0.5 | MEDIUM |
| `full_03_sql_error` | 0 | 0 | 3 | 0 | 0.7 | HIGH |
| `full_04_cloud_service` | 0 | 0 | 7 | 0 | 0.6 | MEDIUM |
| `full_05_access` | 0 | 0 | 6 | 0 | 0.6 | MEDIUM |
| `full_06_config_change` | 0 | 0 | 5 | 0 | 1.3 | MEDIUM |
| `full_07_dependency` | 0 | 0 | 7 | 0 | 0.4 | HIGH |
| `full_08_data_quality` | 0 | 0 | 3 | 0 | 0.6 | HIGH |
| `full_09_code_defect` | 0 | 0 | 3 | 0 | 0.6 | HIGH |
| **Total** | **0** | **0** | **64** | **0** | **8.9** | |
