# ChatGPT's audit of Secant 2e70cb9 (round 3b), its answers word for word

Nothing below has been checked by itself: see findings.md for the check of every point. ChatGPT read text only and ran nothing.
It did not see Gemini's answers or any earlier mark. What it was sent is in package.md.

- Part 1 (service outages): model gpt-6-luna, 28 Dec 2026 01:02:38 UTC, run 738aa740d9394681b1f6e36cb59d9a78, 21,103 tokens in, 8,610 out, 11.10 credits
- Part 2 (data pipelines): model gpt-6-luna, 28 Dec 2026 00:57:12 UTC, run 4b6a988819534daeb02ba9c7d0da8e21, 16,554 tokens in, 8,912 out, 10.76 credits

================ PART 1: SERVICE OUTAGES ================

## CORRECTNESS

**C1 — A broad upgrade is ignored when selecting a specific change; the specific change can be named with HIGH confidence.**  
**File and function:** `secant_court/where.py`, `_the_change`  
**Severity:** critical  
**Exact quote:** `able = [c for f, c in scored if f == 2]`  
**Reproduction:** Use a service with clear-leading telemetry and a new own error line, `invalid JSON payload parse`. Record two changes touching that service 60 seconds before onset: `Upgrade Python runtime` and `Change JSON response parsing`. `failures()` identifies `data`. `fit()` gives the upgrade `1` because its acts include `ANY`, and gives the parsing change `2`. This line retains only the parsing change, so `_the_change` selects it; the shared word `JSON` makes `how` start with `its own error lines`. In `look()`, with `clear` true, that makes `sure` true and names the parsing change with the HIGH band. The upgrade could also have caused the parsing failure, so this is not a uniquely supported cause.  
**Proposed fix:** Treat a nearby `fit == 1` change as a competing plausible cause when it can affect the relevant service; do not name a `fit == 2` change uniquely unless broad changes are ruled out by evidence.  
**How sure:** 99%. **FACT** for the selection and confidence path; the stated incident inputs are a concrete reproduction under the noted telemetry precondition.

**C2 — A change recorded hours after onset can be named as the cause with HIGH confidence.**  
**File and function:** `secant_court/where.py`, `_the_change`  
**Severity:** critical  
**Exact quote:** `onset - 2 * 3600 <= seconds(str(c["at"])) <= onset + LATE`  
**Reproduction:** Set the service’s onset to 12:00 and give it clear-leading telemetry plus a new own ERROR at 12:00: `invalid JSON payload parse`. Record the only change touching it as `Change JSON response parsing` at 17:00. `_changes_near()` retains it because it is within six hours after `started`; `fit()` returns `2` for `data`; the timestamp passes this condition because `LATE` is six hours; `bond()` finds `JSON`. `_the_change()` therefore selects it, and with `clear` true `look()` sets `sure` true. The output names a change recorded five hours after the trouble began as the HIGH-confidence cause, absent evidence that either clock is wrong.  
**Proposed fix:** Do not let a post-onset change be named by time alone. Require independent evidence of clock skew or a causal sequence that places the change before the failure.  
**How sure:** 99%. **FACT** for the time bounds and selection path; the HIGH band follows when the stated `clear` precondition holds.

## ARCHITECTURE

No finding.

## SECURITY

**S1 — A legitimate evidence file can be discarded solely because its basename resembles an answer file.**  
**File and function:** `ingest/anything/sources.py`, `_read`  
**Severity:** medium  
**Exact quote:** `if _ANSWER.search(place.name):  # a test's answer or a label lying in the folder is what someone expects, not what happened`  
**Reproduction:** Put a real incident file named `labels.csv` in the folder with rows containing timestamped service errors. `_ANSWER` matches `labels.csv`; `_read()` marks it `IRRELEVANT`, appends it to `not_read`, and returns before parsing its content. The expected output is that the log evidence is absent from the assembled incident.  
**Proposed fix:** Do not suppress evidence by basename alone. Use explicit trusted answer-file locations or a caller-provided answer-file manifest, and report ambiguous matches for review.  
**How sure:** 99%. **FACT**.

## GENERALIZATION

**G1 — An inert word can suppress an otherwise actionable part of a change title.**  
**File and function:** `secant_court/mechanism.py`, `acts`  
**Severity:** medium  
**Exact quote:** `if INERT.search(part): inert = True; continue`  
**Reproduction:** For the change `Upgrade monitoring agent`, `INERT` matches `monitoring` in the unsplit part. `acts()` skips the part before processing the `upgrade` act and returns an empty set. For an own error line `invalid JSON payload parse`, `fit()` consequently returns `0`, not the upgrade’s broad-change fit. The expected output is that this potentially relevant runtime change is excluded from consideration despite its title saying it was upgraded.  
**Proposed fix:** Identify and remove only the explicitly inert subphrase, then process remaining actions; alternatively, let an actionable runtime-change term take precedence over an inert term in the same part.  
**How sure:** 98%. **FACT**.

**G2 — Monitoring edits described by target or file can be missed because the edit test examines only the summary.**  
**File and function:** `secant_court/where.py`, `_could_fire`  
**Severity:** medium  
**Exact quote:** `text = str(change.get("summary") or "")`  
**Reproduction:** Use an alert named `Checkout errors` and a change recorded 30 minutes before it fired: `{"summary": "Observability update", "target": "Checkout errors", "file": "thresholds.yaml"}`. `_monitor_change()` sees monitoring-related text in the target, but `_could_fire()` checks only the summary. The summary contains neither an `ALERT_EDIT` term nor an `ALERT_ACT` term, so it returns `False` and the change is not named. The expected output under the stated input is failure to identify an alert-threshold change that is described in the file/target metadata.  
**Proposed fix:** Evaluate summary, target, and file together for edit/action terms, while still requiring evidence that the edit could affect the fired alert.  
**How sure:** 97%. **FACT** for the filtering path; the example’s file meaning is an input assumption.

## PERFORMANCE

No finding.

## REGRESSION RISKS

**R1 — A service incident with recorded changes can stop using the telemetry-only path when the alert kind is absent or not exactly `service`.**  
**File and function:** `secant_court/where.py`, `only_telemetry`  
**Severity:** medium  
**Exact quote:** `and (not b.changes or case.alert.get("kind") == "service")`  
**Reproduction:** Provide a case with telemetry, logs, no runs, no snapshot, and one recorded service change; set `case.alert` to `{"fired_at": "2026-01-01T12:00:00Z"}` with no `kind`. The earlier terms pass, but `b.changes` is truthy and `case.alert.get("kind") == "service"` is false, so `only_telemetry()` returns false. The expected output is that this case is not routed through `look()` by a caller that relies on `only_telemetry()` for service-incidents.  
**Proposed fix:** Decide eligibility from the available evidence and incident type, not an exact optional alert-kind string; add routing tests for missing, unknown, and differently cased kinds.  
**How sure:** 83%. **FACT** for the function’s return value; **GUESS** for downstream routing because the dispatcher is not shown.

## NEW FAILURE SCENARIOS

**N1 — Per-pod counters are averaged, so replica-count changes can distort service-level telemetry.**  
**File and function:** `ingest/anything/spans.py`, `as_services`  
**Severity:** medium  
**Exact quote:** `return [(at, column, sum(v) / len(v)) for (at, column), v in together.items()], renamed`  
**Reproduction:** Supply two readings at the same timestamp, `("api-a1b2c-abcde", "requests_total", 100)` and `("api-f3e4d-abcde", "requests_total", 200)`, with both names mapped to service `api`. The function emits `api_requests_total = 150`, not the combined counter value `300`. If a later interval has a different number of replicas, averaging can change the apparent counter trajectory and distort the service’s inferred rise.  
**Proposed fix:** Aggregate counters according to their semantics—typically sum per-pod counter values at a timestamp—while keeping an appropriate aggregation for gauges.  
**How sure:** 97%. **FACT** for the arithmetic; the counter interpretation follows from the `_total` metric name.

**N2 — A severe-level own error can support a HIGH-confidence service cause while being unavailable to change-mechanism matching.**  
**File and function:** `secant_court/where.py`, `_own_errors`  
**Severity:** medium  
**Exact quote:** `not in ("ERROR", "WARN", "WARNING", "FATAL", "CRITICAL")`  
**Reproduction:** Give the clear-leading service a new log with level `SEVERE` and message `invalid JSON payload parse`, plus a nearby `Change JSON response parsing`. The existing log listener recognizes `SEVERE` as serious, but `_own_errors()` excludes it, so `_the_change()` receives no own error lines and cannot match the change. `look()` can still set `reason_of_its_own` from `said.get(node).own` and set `sure` when `clear` is true, leaving the service itself as a HIGH-confidence cause rather than testing the relevant change.  
**Proposed fix:** Use the same recognized severity set as the log-listening path, or centralize severity classification and test every accepted level through both paths.  
**How sure:** 94%. **FACT** for the severity mismatch; the stated HIGH-confidence result requires the specified clear-leading telemetry.

**N3 — A standard service name with a numeric or alphabetic suffix can be mistaken for a pod and merged into another service’s readings.**  
**File and function:** `ingest/anything/spans.py`, `pod_names`  
**Severity:** low  
**Exact quote:** `if m and m.group(1) in services:`  
**Reproduction:** Include `api` in `services` and provide a telemetry node named `api-abcde` that is a distinct service or instance, not a pod. `_POD` matches the trailing five alphanumeric characters and yields `api`; `pod_names()` maps `api-abcde` to `api`; `as_services()` then combines its readings with `api` readings at matching timestamps. The expected output is an unintended merge.  
**Proposed fix:** Require corroboration such as a known pod naming convention, explicit instance metadata, or multiple pod-shaped siblings before applying the generic suffix rule.  
**How sure:** 95%. **FACT** for the mapping rule and merge; the input’s intended identity is stipulated.

**N4 — The second-cause detector can treat an error-rate rise as a separate cause without checking whether the errors are new own errors.**  
**File and function:** `secant_court/where.py`, `_second_cause`  
**Severity:** medium  
**Exact quote:** `new = (fails >= 1 / 3 and fa >= 0.1 and fa > 2 * fb + 0.02) or ...`  
**Reproduction:** Make service `checkout` the named lead. Give `catalog` a path with `p.begins = 0.4`, but its own-span failure shares before and after are `fb = 0.05` and `fa = 0.12`; provide no evidence that the failures begin in `catalog` rather than being propagated, while the path’s failure fraction is above one third. This condition classifies `catalog` as new because `0.12 > 2 * 0.05 + 0.02`; if the other eligibility checks pass, it is returned as a second cause. The expected output is not to assert an independent cause from these aggregates alone.  
**Proposed fix:** Require corroborating trace-level evidence that the candidate’s own failures are new and not downstream of the named service, and test the boundary case where the measured rise is exactly the threshold.  
**How sure:** 88%. **FACT** for the threshold computation; **GUESS** for the overall returned result because `Path` construction and the full trace fixture are not included.

**N5 — A file-level word such as “alert” can cause a monitoring change to be considered even when the file is not an alert-rule change.**  
**File and function:** `secant_court/where.py`, `_monitor_change`  
**Severity:** low  
**Exact quote:** `MONITORING.search(f"{c.get('summary') or ''} {c.get('target') or ''} {c.get('file') or ''}")`  
**Reproduction:** With no service trouble, an alert firing at 12:00, and one change at 11:00 with summary `Rename service`, target `checkout`, and file `alerts-dashboard-readme.md`, the monitoring regex matches the filename. If the summary also happens to satisfy `_could_fire()`’s edit/action and alert-related-word checks (for example, `Change Checkout alert threshold documentation`), the change can be returned as the sole monitor change and named as the likely reason the alert fired, despite being a documentation-only file edit.  
**Proposed fix:** Determine whether the changed artifact is an executable alert rule or configuration, rather than treating a filename substring as sufficient evidence; distinguish documentation and dashboard artifacts from rule evaluation changes.  
**How sure:** 87%. **FACT** for candidate matching; **GUESS** for the final match because it depends on the alert text and `_could_fire()` bond.

## COULD NOT JUDGE

The incident dispatcher and downstream confidence-band serialization are not shown, so I cannot verify the routing impact of `only_telemetry()` or the exact external representation of LOW/MEDIUM/HIGH. I also cannot independently verify the builder’s results, the omitted test and case-generation code, the definitions of `Path`, `Reading`, and change ingestion, or whether timestamp normalization elsewhere corrects recorded changes that appear after onset.

================ PART 2: DATA PIPELINES ================

## CORRECTNESS

**C1 — Ledger doubt can close a real mismatch as a false alarm**  
- **File and function:** `secant_court/observe.py`, `false_alarm` / `ledger_in_doubt`
- **Severity:** critical
- **Quote:** `if LEDGER_DOUBT and (doubt := ledger_in_doubt(case)): return dict(confidence=0.45, band="LOW", ...)`
- **Reproduction:** Give the case three successful day runs, `current=100`, `ledger[day]=70`, and earlier published values `[98, 101, 99]`. Give the ledger earlier values `[99, 100, 101]`, and a log message on or after that day saying `finance ledger for 2026-01-02 is still closing`. The report lies inside its historical range; the ledger is far from its own. `ledger_in_doubt` returns a reason, and `false_alarm` returns `band="LOW"` before checking whether the alert is a known mismatch or whether the report is actually wrong. If 70 is the correct value and the log is misleading, the real incident is closed.
- **Proposed fix:** Treat this as a reason to lower confidence or request ledger verification, not as sufficient grounds to close the incident. Require independently corroborated ledger incompleteness and preserve the mismatch as unresolved.
- **How sure:** 97%
- **FACT / GUESS:** The unconditional early return is **FACT**. That it closes a real incident depends on the supplied values being semantically wrong, so that outcome is **GUESS**.

**C2 — Repaired data can cause an edit to be cleared without evidence about when it ran**  
- **File and function:** `secant_court/trial.py`, `_after_its_run`
- **Severity:** high
- **Quote:** `if in_place == "changed" and TIME_WHEN_CHANGED: ... return CLEARED`
- **Reproduction:** Set `s.at="2026-01-02T01:30:00"`, the target job’s last run start to `01:00`, and the alert time to `02:00`. Set the observed report to `100`. Make the current query replay to `120` and its undone form replay to `110`. `_in_place` returns `"changed"` because neither replay is near the observed value; `_after_its_run` returns `CLEARED`, and the suspect’s timing test clears it. Those replays do not establish whether the edit was present when the report was made: both can differ because the data has since changed.
- **Proposed fix:** Return `NOT_TESTABLE` when neither replay matches the observation. Do not clear the suspect based on an inability to reconstruct historical data.
- **How sure:** 96%
- **FACT / GUESS:** The branch and return value are **FACT**. Whether the edit was the actual cause in a particular incident is **GUESS**.

**C3 — Missing lineage metadata can let a replay report a stale total as if it ran successfully**  
- **File and function:** `secant_court/replay.py`, `replay`
- **Severity:** high
- **Quote:** `after_change = bool(moved & {t for t in b.jobs[job].get("inputs", [])})`
- **Reproduction:** Replace a `raw` table through `views={"raw": ...}`. Let an intermediate job’s SQL read `raw` and use `current_timestamp`, but let its recorded `inputs` list be empty. Let the job write `enriched`, and let the final query total `enriched`. The job is non-repeatable, so the loop skips it; because `after_change` is false, it does not return the new “experiment void” error. The final query reads the stored `enriched` table and can return its old total, e.g. `100`, rather than the total implied by the replacement `raw` data, e.g. `200`.
- **Proposed fix:** Determine dependencies from the inspected SQL as well as recorded `inputs`, or conservatively return `None` when a skipped step might read any changed table.
- **How sure:** 90%
- **FACT / GUESS:** The metadata-only check and skip path are **FACT**. The described incident output depends on the stated metadata and SQL inputs, so the exact stale value is **GUESS**.

**C4 — The additivity guard misses common camel-case rate names**  
- **File and function:** `secant_court/bundle.py`, `not_addable` / `day_value`
- **Severity:** medium
- **Quote:** `_NOT_ADDED = re.compile(r"(^|_)(avg|average|mean|median|rate|ratio|pct|percent|percentage|share|per)(_|$)", re.I)`
- **Reproduction:** Use a table with two rows for the day and a numeric column named `averageRevenue`, with values `10` and `20`. `not_addable("averageRevenue")` is false because `average` is not bounded by underscores or string boundaries. `day_value` therefore returns `30`, although adding two per-row averages is not a valid daily average.
- **Proposed fix:** Do not infer aggregation semantics solely from a name regex. Carry an explicit aggregation rule for the alert’s value column; when it is unknown and there are multiple rows, return `None`.
- **How sure:** 97%
- **FACT / GUESS:** The regex result and resulting sum are **FACT**. That the metric is an average rather than an additive quantity follows from the example’s stated meaning.

## ARCHITECTURE

No finding.

## SECURITY

No finding.

## GENERALIZATION

No separate finding beyond the concrete vocabulary and naming failures in NEW FAILURE SCENARIOS.

## PERFORMANCE

No finding. The new timing check can perform two replays per eligible change, but the supplied material does not show the replay budget or enough call-volume details to establish a concrete performance failure.

## REGRESSION RISKS

**R1 — Historical reference calculation still sums columns that the new replay path treats as non-additive**  
- **File and function:** `secant_court/observe.py`, `_published_history` (used by `find_reference`)
- **Severity:** medium
- **Quote:** `SELECT CAST(SUM({quoted(number)}) AS DOUBLE) ... GROUP BY {day_of(day_col)}`
- **Reproduction:** With no ledger, use a report input containing two regional rows per day and a numeric `average` column with values `10` and `20`. The new `day_value` guard refuses to total multiple rows for that column, but `_published_history` still sums it and records historical daily values of `30`. `find_reference` can then use a median of `30` as the expected report level, even though the same data cannot supply a valid aggregate average.
- **Proposed fix:** Apply the same explicit aggregation policy in historical reference calculation as in daily totals; return no reference when a multi-row non-additive metric has no valid aggregation rule.
- **How sure:** 92%
- **FACT / GUESS:** The history query’s `SUM` is **FACT**. The example’s correct aggregate being unavailable without weights is a property of the specified average, not something the code can infer.

## NEW FAILURE SCENARIOS

**N1 — A future log entry can affect an older incident’s ledger assessment**  
- **File and function:** `secant_court/observe.py`, `ledger_in_doubt`
- **Severity:** medium
- **Quote:** `said = next((e["msg"] for e in b.logs if (e.get("ts") or "")[:10] >= day ...), None)`
- **Reproduction:** Analyze day `2026-01-02` with the same report and ledger values as C1, but put the matching “ledger still closing” message at `2026-01-03T02:05:00`. The date condition accepts it, `ledger_in_doubt` can return a reason, and `false_alarm` can close the Jan 2 case as LOW. The log is from the following day, not evidence that the Jan 2 ledger was unfinished.
- **Proposed fix:** Bound qualifying log timestamps to the incident day and relevant ledger publication window; require a timestamp and an explicit relation to that day’s ledger.
- **How sure:** 98%
- **FACT / GUESS:** The date predicate and its acceptance of later dates are **FACT**. Whether the later message is irrelevant is **GUESS** for any particular log.

**N2 — An unrelated node’s matching text can trigger ledger doubt**  
- **File and function:** `secant_court/observe.py`, `ledger_in_doubt`
- **Severity:** medium
- **Quote:** `b.logs if (e.get("ts") or "")[:10] >= day and _LEDGER_WORDS.search(e["msg"]) and _UNFINISHED.search(e["msg"])`
- **Reproduction:** Use a day with `current=100`, `ledger_today=70`, three normal historical report values, and successful runs. Add a same-day message from an unrelated application node: `Settlement totals are provisional until the month-end close finishes`. The scan does not check the node or whether it relates to this incident’s ledger; it accepts the message and may return the LOW false-alarm result.
- **Proposed fix:** Associate the message with the ledger job or source and the specific day/ledger record before using it as evidence.
- **How sure:** 95%
- **FACT / GUESS:** The scan’s lack of node or source filtering is **FACT**. The example’s message being unrelated is stipulated.

**N3 — A plausible unfinished-ledger wording is not recognized**  
- **File and function:** `secant_court/observe.py`, `ledger_in_doubt`
- **Severity:** low
- **Quote:** `_LEDGER_WORDS = re.compile(r"\b(ledger|settlement|finance|reconcil\w*|general books|close of books)\b", re.I)`
- **Reproduction:** Give the case fewer than three usable historical ledger values, and add a same-day log: `accounting: books for 2026-01-02 are not closed yet`. The unfinished regex can match `not closed`, but `_LEDGER_WORDS` does not match `accounting` or the phrase `books`; `said` remains `None`. With no ledger-history basis for `ledger_odd`, this line alone does not produce ledger doubt.
- **Proposed fix:** Use structured ledger status where possible; otherwise broaden and test the vocabulary, including the builder’s own `accounting` wording.
- **How sure:** 98%
- **FACT / GUESS:** The regex mismatch is **FACT**. Whether that message is reliable evidence of incompleteness is **GUESS**.

**N4 — “Late settlements arrive tomorrow” is not treated as an unfinished status**  
- **File and function:** `secant_court/observe.py`, `ledger_in_doubt`
- **Severity:** low
- **Quote:** `_UNFINISHED = re.compile(r"\b(partial\w*|incomplete|unfinished|still (closing|loading|running|open)|not (yet )?(closed|final\w*|complete\w*)|pending|provisional|preliminary|delayed|missing batch\w*)\b", re.I)`
- **Reproduction:** Use fewer than three ledger-history values and a same-day log message `ledger export ran early; late card settlements arrive tomorrow`. The message contains a ledger term, but none of the unfinished alternatives matches `ran early` or `arrive tomorrow`; `said` is not set, and this line alone cannot trigger doubt.
- **Proposed fix:** Add tested patterns for delayed-arrival statements, or represent batch completeness explicitly rather than relying on free-text matching.
- **How sure:** 97%
- **FACT / GUESS:** The non-match is **FACT**. Whether the delayed settlements make this ledger incomplete is **GUESS**.

**N5 — A legitimate ledger level shift can be mistaken for an odd ledger**  
- **File and function:** `secant_court/observe.py`, `ledger_in_doubt`
- **Severity:** medium
- **Quote:** `ledger_odd = len(theirs) >= 3 and abs(ledger_today - statistics.median(theirs)) > max(max(theirs) - min(theirs), 0.04 * abs(statistics.median(theirs)))`
- **Reproduction:** Give the prior ledger values `[99, 100, 101]`, prior report history `[158, 160, 162]`, `ledger_today=150`, and `current=160`, with all day runs successful. The report is within its own history; the ledger is below the report and far from its prior median, so `ledger_odd` is true. `ledger_in_doubt` returns a doubt reason and `false_alarm` returns LOW, even if the ledger’s shift is legitimate and the report is the faulty value.
- **Proposed fix:** Compare ledger values across aligned dates and account for known level changes; do not treat deviation from a short prior median as evidence that the ledger is wrong.
- **How sure:** 90%
- **FACT / GUESS:** The threshold calculation and branch are **FACT**. The shift being legitimate and the report being faulty are stipulated assumptions, hence **GUESS**.

## COULD NOT JUDGE

I would need the complete unmerged repository, especially `case.py`, the rest of `decide.py`, the full replay and SQL-eligibility tests, and the incident schemas and aggregation contracts. I would also need independently reproduced test results and examples of timestamp normalization, ledger provenance, and replay-budget behavior to assess final confidence bands and end-to-end outcomes beyond the branch-level traces above.
