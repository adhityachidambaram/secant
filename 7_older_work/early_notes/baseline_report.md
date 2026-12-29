# Secant baseline against the new brief (commit 5b68828, Dec 27)

- First pass: I read the code, the docstrings and the research reports, and searched for each item. "There" means code exists; it does not mean it was measured against the brief.
- This computer: 4 cores, about 15 GB memory, no GPU. Zenodo and Hugging Face are refused by its network settings.

## Tests of the unchanged code on this computer
- 449 pass, 262 fail, 27 errors (published: 738 pass on the laptop).
- Almost all failures have one cause: the database's time-zone add-on (DuckDB "icu") can't be downloaded here, so every test that sets a time zone stops.
- It ships on PyPI as `duckdb-extension-icu`, which isn't in the project's lists, so installing it needs your yes.

## Brief, part by part

| Part | Requirement | State | Where |
|---|---|---|---|
| A | Observe, real or false alarm, severity | There | secant_court/observe.py, court.py |
| A | Hypotheses, evidence for and against, timeline, symptom vs cause | There (data path); partly for services | census.py, trial.py, where.py, paths.py |
| A | Level 2 separate, stops at the gate | There | agent/gate.py, secant_court/remedy.py, decide.py |
| B | Formats: JSON, JSONL, CSV, TSV, YAML, logs, SQL, diff, Parquet, DuckDB, ZIP, GZIP, Git | There | ingest/anything/sources.py, ingest/git_history.py |
| B | Formats: TAR, nested archives, XML, Avro, ORC, syslog header, OTLP, Jaeger, Zipkin, Prometheus text, Terraform, K8s manifests | Missing or partial (ORC named only) | none |
| B | Per-file status (processed, partial, corrupted, unsupported, irrelevant, manual) and an ingestion manifest | Partial: a "not read" list and counts in source.json | ingest/anything/assemble.py |
| B | Encoding detection, near-duplicates, streaming, memory-bounded reads of multi-GB files | Partial: files above a size limit are cut; Parquet and DuckDB are read in place | sources.py |
| C | Statistical detection: robust rises, CUSUM | There | telemetry.py, trend.py, health.py |
| C | EWMA, change-point, STL, Isolation Forest and other ML detectors, deep models | Missing | none |
| C | Log templates (Drain-style), rare events | Partial: lines grouped by shape with numbers masked | said.py |
| C | Data quality: nulls, duplicates, volume, new values, broken keys, freshness | There | health.py, oddrows.py |
| D | Information gain for the next step | There | next_step.py |
| D | Time and memory budget manager | Partial: query budget only | context.py |
| E | Dependency graph from traces, logs, lineage | There | paths.py, ingest/anything/graph.py |
| E | Counterfactual tests (undo on a copy) | There | undo.py, replay.py, repair.py |
| E | Granger or causal discovery | Missing (on purpose so far) | none |
| F | Unfamiliar failure kinds | Partial: 10 of 24 right on four new kinds; 5 of 12 sure answers wrong | SECANT_RESEARCH/reports/findings.md |
| F | Novelty or out-of-distribution check before being sure | Missing | signs.py (only belief and plain-sign rules) |
| G | Progressive phases, cheap first | Partial: trial runs cheapest tests first | trial.py |
| H | Research acquisition scripts with checksums and resumable manifest | There, run by hand | SECANT_RESEARCH/acquisition_scripts |
| H | Scheduled research cycles | Missing (a routine, set up from the main chat) | none |
| I | Frozen tests, written before opening | There, by practice | SECANT_RESEARCH/model_evaluation_plan.md |
| I | Champion and candidate gate as code, with rollback | Missing | none |
| J | Level 1 record with timeline, hypotheses, evidence ids, confidence, missing evidence | There | schemas/, secant_court/package.py |
| K | Injection, secrets, read-only, audit log | There | guardrails/, service/security.py |
| K | Safe archive extraction (path traversal, zip bombs) | Not checked yet | sources.py |

## Gaps ranked by help on hidden judge bundles within 15 minutes
1. **Unfamiliar failure kinds and false certainty** (Part F): the one measured weakness; a judge's unseen bundle is exactly this.
2. **Trace and metric formats** (Part B): OTLP, Jaeger, Zipkin, Prometheus text. Secant's strongest signs come from requests; a judge bundle in these formats would lose them.
3. **Per-file manifest with the six statuses** (Part B): judges see what was read and what wasn't.
4. **TAR and nested archives, safe extraction** (Parts B, K).
5. **Time and memory budget, with graceful stop** (Part G).
6. **Champion and candidate gate as code** (Part I).
7. **More detectors (EWMA, change-point)**: only where a test shows a gain.
8. **Scale**: measure throughput and memory here; anything about billions of records is design, not tested.

## Parts K to N (added Dec 27)

### Part K: security and trust
| Requirement | State | Where |
|---|---|---|
| Prompt-injection resistance, data kept apart from instructions | There | guardrails/injection_guard.py; bundle text is never sent as instructions |
| Secret detection and credential masking | There | config/redaction_patterns.yaml, guardrails/redactor.py |
| Personal data redaction | There (patterns in the same list) | redaction_patterns.yaml |
| Safe archive extraction, path traversal | There from Phase 2: archives are read in memory, an entry that leaves the bundle or is a link is never read | ingest/anything/sources.py |
| Resource exhaustion | There from Phase 2: 50 MB a file, 200 MB once unpacked, 2,000 files, 3 levels of nesting | sources.py |
| Parser isolation | Partial: every parser is pure Python on bytes in memory; no separate process yet | sources.py, spans.py |
| Read-only tools, audit log | There | secant_court/sqlguard.py, service/security.py (each audit line sealed with the one before) |
| Never run scripts from a bundle | There: code files are marked "needs a person" and never run | sources.py |

### Part L: benchmark laboratory
| Dimension | State | Where |
|---|---|---|
| Detection: precision, recall, false-positive rate, delay | Partial: false alarms and delay for data checks | bench/detection.py, score_testbed.py |
| Detection: macro F1, PR-AUC | Missing | none |
| Classification: failure-domain accuracy, unknown-class recognition | Missing as numbers | none |
| Diagnosis: top-1, top-3, localisation | There | train_ranker.py, bench/suite.py |
| Diagnosis: causal-chain accuracy | Missing as a number | none |
| Evidence: citation correctness, unsupported claims | Partial: citations are verified, not scored | guardrails/citation_verifier.py |
| Uncertainty: Brier, calibration error, abstention | Partial: "sure" is counted; Brier and calibration error are not reported | train_ranker.py |
| Efficiency: runtime, peak memory, records processed | There for reading from Phase 2 | SECANT_RESEARCH/ingestion/measure.py, bench/scale.py |
| Efficiency: tool calls, tokens | There (counted and capped at 40 calls) | telemetry/usage_tracker.py, config/budgets.yaml |
| Three tracks: known, new combinations, unseen | Partial: known and unseen exist (seeds and kept kinds); new combinations are not separated | train_ranker.py |
| Related variants kept out of both sides | There: drawn systems are split by seed and whole system | train_ranker.py |
| Per failure class and per modality | There for kinds and for all, logs, readings | train_ranker.py test |

### Part M: modules
- Mapped in docs/module_map.md. Code is not moved: no test shows a gain from a move.

### Part N: order of work
| Phase | State |
|---|---|
| 1 Inspection and baseline | Done |
| 2 Ingestion | Done (see the Phase 2 report) |
| 3 Detection | Not started |
| 4 Hypotheses | There before; not changed |
| 5 Evidence and graph | There before; not changed |
| 6 Causal diagnosis | There before; not changed |
| 7 Unknown failures | Next |
| 8 to 12 | Not started |
