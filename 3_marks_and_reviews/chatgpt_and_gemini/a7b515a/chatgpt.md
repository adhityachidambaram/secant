# ChatGPT's review of Secant a7b515a (round 7), its answer word for word

Nothing below has been checked by itself: see findings.md. ChatGPT read text only and ran nothing. It did not see Gemini's answer or any earlier mark. What it was sent is in package.md.

- One question, two jobs (audit, strategies): model gpt-6-luna, 28 Dec 2026 09:23:18 UTC, run 61feb8752c3f4aa68542dff2ce12953f, 24,959 tokens in, 8,865 out, 11.66 credits

## JOB 1 — AUDIT OF THE DIFF

### CORRECTNESS
No finding.

### ARCHITECTURE
No finding.

### SECURITY
No finding.

### GENERALIZATION
**G1 — `ingest/anything/assemble.py`, `_readings_shaped` — severity: medium**

- **Quote:** `if any(_RUN_WORDS.search(str(c)) for c in cols):`
- **Reproduction:** Give `_readings_shaped` rows with columns `time`, `job_queue_depth`, and `cpu_pct`, and numeric values in the latter two. `_RUN_WORDS` matches `job_queue_depth` through `^job`, so the function returns `False` even though these are time-series readings.
- **Wrong output:** A valid readings table is rejected as readings, potentially removing telemetry evidence from diagnosis.
- **Proposed fix:** Treat job-run tables as such based on a combination of structural signals—such as run identifiers plus status/attempt fields—not a match on any single column name. Add positive shape checks for time-series measures, including metrics whose names contain “job” or “runtime.”
- **How sure:** 99% — **FACT** for the function’s return value; downstream evidence loss follows if this function gates ingestion.

### PERFORMANCE
No finding.

### REGRESSION RISKS
**R1 — `secant_court/where.py`, `_the_change` — severity: medium**

- **Quote:** `if before and not any(str(v).lower() in m.lower() for m in before):`
- **Reproduction:** Let onset be `1000`; a WARN at `1060` says `cache warmup`; a change at `1120` introduces `db-primary`; an error at `1130` repeats `db-primary` in a connection failure. Assume the change is the candidate returned as `found`, and `echoed(found, errors)` returns `db-primary`. `early(1120)` returns the earlier WARN, which does not contain that value, so this branch returns `(None, "")`.
- **Wrong output:** The candidate change is discarded even though the earlier log is an unrelated warning and the later failure echoes the changed value.
- **Proposed fix:** Suppress a post-onset change only when comparable earlier errors indicate the same failure mechanism was already present—not merely because any WARN/ERROR preceded the recorded change. Preserve uncertainty about clocks without discarding the candidate outright.
- **How sure:** 90% — **FACT** for the branch behavior given the stated inputs; whether the change is truly causal is necessarily case-dependent.

### NEW FAILURE SCENARIOS
No finding.

## JOB 2 — STRATEGIES

1. **A — Separate symptoms from causes using directed evidence.** In `secant_court/where.py:look`, combine trace order and service-to-service blame from `secant_court/said.py:where_blame_ends` with each service’s own failures and resource changes. Pseudocode: `for each candidate: score own failures + upstream/downstream trace evidence + compatible change; reduce score when evidence shows it only reports another service's failure; abstain if direction is ambiguous`. Evidence: request spans, error ownership and blame, telemetry, changes, and dependency relationships. It can go wrong when traces are incomplete or logs name a service incidentally. Test with fresh cases varying log wording, caller/callee topology, event order, and missing spans; measure root-cause accuracy and abstention, and ensure innocent downstream services are not blamed.

2. **A — Search for causes on connected services, not only the symptomatic service.** In `where.py:_changes_near` and `look`, inspect temporally plausible changes along the dependency graph in both directions, then require mechanism compatibility before attributing blame. Pseudocode: `candidates = changes touching named_node or dependency_neighbors(named_node); keep candidates within time window and compatible with observed failures; rank, do not promote solely for proximity`. Evidence: dependency map, traces, changes, and failure mechanisms from `secant_court/mechanism.py`. It can go wrong when dependency maps are stale or a change affects many services. Test by varying which service changed, which service first reports trouble, change timing, and unrelated nearby changes; innocent adjacent services must remain unblamed.

3. **B — Continue after the first cause and partition the remaining evidence.** In `where.py:look` and `secant_court/paths.py:follow`, detect independent clusters of failing requests, resource movements, and failure origins rather than returning one best cause and one optional second cause. Pseudocode: `clusters = partition incident evidence by trace/time and independent failure signal; for cluster in clusters: rank causes independently; emit only supported causes; leave unresolved clusters open`. Evidence: per-trace spans, failure starts, telemetry, logs, and changes. It can go wrong by splitting one cascading outage into multiple incidents. Test with two outages that overlap, are separated in time, or share a downstream service; measure both-cause recall and false splitting, while single-cause cascades stay one incident.

4. **C — Track evidence provenance and independence for ledger comparisons.** In `secant_court/observe.py:ledger_in_doubt` and `false_alarm`, record which jobs and data sources produce the report, snapshot, and ledger; do not treat agreement as independent confirmation when sources share an upstream job or copied data. Pseudocode: `if sources share lineage or completeness is unverified: mark comparison dependent/in_doubt; never close as fine on that comparison alone`. Evidence: job runs, recorded changes, snapshot, report, ledger history, and logs. It can go wrong by being overly cautious when genuinely independent sources happen to share infrastructure. Test with copied ledgers, partial runs, shared producers, and truly independent totals; measure false closures and unnecessary abstentions, and keep honest independent agreement eligible to close.

5. **C — Model monitoring as a fallible sensor, not ground truth.** In `secant_court/where.py:_monitor_change` and its alert-handling callers, assess monitoring changes and signal completeness before using an alert or missing alert as evidence. Pseudocode: `monitor_reliability = check recent monitor changes + missingness + agreement with independent telemetry/traces; downweight unreliable alert evidence; abstain if no independent signal remains`. Evidence: monitor-related changes, alert history, telemetry, logs, and traces. It can go wrong when real incidents affect several independent signals at once or when monitoring changes are harmless. Test with muted, noisy, delayed, and correctly functioning monitors, including real outages during monitor changes; measure missed incidents and false root causes.

6. **D — Add an explicit, evidence-gated healthy outcome.** In `secant_court/observe.py:false_alarm` and the final decision/report path, distinguish “healthy” from “no cause found.” Pseudocode: `if coverage is sufficient and independent checks agree and no incident signals remain: healthy; elif evidence is missing or conflicting: insufficient evidence; else: incident`. Evidence: run completeness, ledger independence, trace/log/telemetry coverage, and alert context. It can go wrong by calling a quiet but poorly instrumented incident healthy. Test with healthy folders that vary in volume and coverage, plus incidents with missing signals; measure healthy precision and real-incident false closures.

## COULD NOT JUDGE

I would need the complete diff from public commit `f62ff8f` to `a7b515a` (the supplied diff is against `5892c40`), the full current versions of the cut functions and their callers, and independently runnable tests/fixtures for the changed paths. I also could not verify the builder’s reported results or assess the SQL replay behavior across supported database engines from the material provided.
