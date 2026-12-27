# Where each part of the brief lives in the code

- The brief (Part M) suggests module names. Secant already has working code for most of them under other names.
- Code is not moved to match the names: a move would change every import and every published reproduction step, and no test shows a gain from it.
- Each row names the folders that do that job today, and what is still missing.

| Brief's module | Where it is now | Missing |
|---|---|---|
| /secant | `secant_court/` (the investigation), `agent/` (the orchestrated run), `service/` (API), `frontend/` | – |
| /ingestion | `ingest/anything/` (any bundle), `ingest/` (a project's warehouse, Git and SQL), `ingest/anything/stream.py` (files too large to hold) | – |
| /parsers | `ingest/anything/sources.py` (by content: JSON, JSONL, YAML, CSV/TSV, SQL, diffs, settings, text logs, ZIP, TAR, GZIP), `ingest/anything/spans.py` (OpenTelemetry, Jaeger, Zipkin, Prometheus text and API), `ingest/anything/lines.py` (log lines) | Avro (needs the `fastavro` package), ORC, XML, syslog headers |
| /profiling | `ingest/anything/sources.py` `manifest()` (every file, its kind and one of six statuses), `ingest/anything/columns.py`, `ingest/anything/measurements.py` | per-column profiles in the manifest |
| /indexing | `ingest/anything/entities.py` (names), `secant_court/bundle.py` (one DuckDB copy of the rows) | a text index for large log sets |
| /detection | `secant_court/telemetry.py` (robust rises), `trend.py` (CUSUM), `health.py` (data checks), `oddrows.py`, `drift.py`; `bench/detection.py` compares them with three-sigma and Isolation Forest | EWMA and change-point, only if a test shows a gain |
| /classification | `ingest/anything/recognise.py`, `ingest/anything/meaning.py` (what a record is), `secant_court/observe.py` (real or false alarm, severity) | a measured unknown-class answer |
| /investigation | `secant_court/court.py`, `trial.py`, `census.py`, `next_step.py` (information gain), `agent/investigate.py` | a time and memory budget for the whole run (the query budget is `context.py`) |
| /hypothesis_engine | `secant_court/census.py` (suspects), `case.py`, `claims.py` | – |
| /evidence_engine | `secant_court/bundle.py` (`cite`), `guardrails/citation_verifier.py` | – |
| /dependency_graph | `secant_court/paths.py` (requests), `ingest/anything/graph.py` (lineage), `agent/graph.py` | – |
| /causal_analysis | `secant_court/undo.py`, `replay.py`, `repair.py` (undo on a copy and replay), `stops.py`, `said.py` | Granger-style tests, not chosen so far |
| /diagnosis | `secant_court/decide.py`, `where.py` (services), `signs.py` with `signs.json` (learned weights) | – |
| /confidence | `secant_court/belief.py`, `belief.json`, `guardrails/uncertainty_checker.py` | a check for new-looking cases before "sure" (Phase 7) |
| /reasoning_trace | `schemas/reasoning_trace.py`, `secant_court/explain.py` | – |
| /research_agent | `SECANT_RESEARCH/acquisition_scripts/`, `extraction_scripts/` | scheduled cycles (designed, set up from the main chat) |
| /dataset_registry | `SECANT_RESEARCH/dataset_inventory.csv`, `SECANT_RESEARCH/dataset_provenance.json`, `SECANT_RESEARCH/download_manifest.csv` | – |
| /reconstruction | `SECANT_RESEARCH/reconstructed_incidents/` (testbed, systems), `synthetic_scenarios/`, `SECANT_RESEARCH/ingestion/formats.py` (any recording as OTLP, Jaeger, Zipkin, Prometheus, or an untidy bundle) | – |
| /learning_pipeline | `SECANT_RESEARCH/benchmarking/train_ranker.py`, `SECANT_RESEARCH/benchmarking/train_quiet_signs.py`, `bench/train_belief.py`, `SECANT_RESEARCH/benchmarking/promote.py` (the gate and the way back) | – |
| /benchmarking | `SECANT_RESEARCH/benchmarking/`, `bench/` (suite, publish, stats with Wilson intervals and McNemar), `SECANT_RESEARCH/ingestion/measure.py` | Brier and calibration error reported per track |
| /security | `guardrails/` (injection, redaction, citations), `service/security.py` (sealed audit log), `secant_court/sqlguard.py`, `ingest/anything/sources.py` (archives read in memory only, no path outside the bundle, no links, nesting and size limits, code never run) | – |
| /level2_remediation | `secant_court/remedy.py`, `repair.py`, `mend.py`, `agent/gate.py` | – |
| /approval_package | `secant_court/package.py`, `schemas/` | – |

- Tool calls are counted in `telemetry/usage_tracker.py` (`total_tool_calls`, `blocked_tool_calls`).
