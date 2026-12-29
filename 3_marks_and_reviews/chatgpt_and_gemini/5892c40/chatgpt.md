# ChatGPT's audit of Secant 5892c40 (round 6), its answers word for word

Nothing below has been checked by itself: see findings.md for the check of every point. ChatGPT read text only and ran nothing.
It did not see Gemini's answers or any earlier mark. What it was sent is in package.md.

- Part 1 (service outages): model gpt-6-luna, 28 Dec 2026 06:00:50 UTC, run 7037911f57134255bcaa4349c2b8318d, 20,589 tokens in, 9,758 out, 11.67 credits
- Part 2 (data pipelines): model gpt-6-luna, 28 Dec 2026 05:54:54 UTC, run c48e948944f54d0c9ea12215e4596532, 20,301 tokens in, 8,192 out, 10.78 credits

================ PART 1: SERVICE OUTAGES ================

## CORRECTNESS

### C1 — A post-onset change can be named as the cause at HIGH confidence
- **File and function:** `secant_court/where.py`, `_the_change` / `_which_change`
- **Severity:** critical
- **Quote:** `if len(echo) == 1:  # a particular value the change brought in, repeated by the errors, outweighs any title`
- **Reproduction:** Set the trouble onset to `2026-03-01T12:00:00Z`. Record a change to the affected service at `2026-03-01T12:02:00Z`, with `before="route: /v1/orders"` and `after="route: /v2/orders"`. Give the service new own error lines containing `/v2/orders` and a data failure, and arrange the telemetry so the lead is clear and has its own new errors. `_which_change` finds the unique echoed value and returns the change. `_the_change` does not filter it: it is not more than `AFTER_SKEW` (600 seconds) after onset and its summary is not a remedy. The returned explanation still starts with “its own error lines”; `look` can therefore set `sure=True` and name the **later** change at HIGH confidence.
- **Proposed fix:** Never treat a change recorded after onset as causal evidence unless there is independent evidence that its timestamp is wrong. At minimum, exclude all post-onset changes from cause selection, not just later remedies.
- **How sure:** 94%
- **FACT / GUESS:** FACT for the selection and confidence path; GUESS that `_changes_near` includes the stated two-minute-later change.

### C2 — One caller’s denied log line is treated as proof the caller is at fault
- **File and function:** `secant_court/where.py`, `_denied_caller` / `look`
- **Severity:** critical
- **Quote:** `if len(callers) != 1: return None`
- **Reproduction:** Let `server="payments"` be the clear telemetry lead. Its own new errors contain `403 permission denied`. Add one log line from `checkout` after onset whose message says `403 payments permission denied`; add no other non-server log line mentioning `payments` with an access failure. Make `checkout` appear in ranked telemetry and have its own new error evidence. `_denied_caller` counts exactly one caller and returns `checkout`. `look` replaces the lead with `checkout`; the original `clear` value remains in force, and `checkout`’s own evidence can satisfy `reason_of_its_own`. The result can name `checkout` at HIGH confidence even if a changed `payments` ACL is what caused the denials.
- **Proposed fix:** Treat this pattern as evidence of a caller/server relationship, not proof of which side is faulty. Require corroboration such as caller-side credential/config changes or evidence that other callers succeed under the same server policy; otherwise keep the cause insufficient or ambiguous.
- **How sure:** 90%
- **FACT / GUESS:** FACT for the one-caller reassignment and subsequent confidence calculation; GUESS that a particular incident’s telemetry meets the stated ranking conditions.

### C3 — All-unplaced samples bypass the new filtering
- **File and function:** `ingest/anything/assemble.py`, `_Reading._set_aside_unplaced`
- **Severity:** medium
- **Quote:** `if unplaced and len(unplaced) < len({split_name(n)[0] for _, n, _ in self.found.samples}):`
- **Reproduction:** Have one span name `checkout`, so `known == {"checkout"}`. Provide samples whose only owner is `orphan`; make no request, log line, or alert name `orphan`, and do not place its files beside any known owner’s file. `unplaced == {"orphan"}` and the total owner set is also `{"orphan"}`. The strict `<` condition is false, so `self.found.samples` is left unchanged instead of filtering out `orphan`.
- **Proposed fix:** Filter every unplaced owner, including when all owners are unplaced. If dropping all readings would leave no usable telemetry, record that fact explicitly rather than retaining unplaced data.
- **How sure:** 99%
- **FACT / GUESS:** FACT that the samples remain in `self.found.samples`; GUESS that downstream ranking consequently names or elevates the unplaced owner.

### C4 — A unique echoed value can override whether the change’s mechanism fits
- **File and function:** `secant_court/where.py`, `_which_change`
- **Severity:** medium
- **Quote:** `if len(echo) == 1:`
- **Reproduction:** Record a change on the affected service with `summary="Show the new dashboard"`, `before='title: "old-view"'`, and `after='title: "orders-v2"'`. Give the service own new errors containing `cannot parse orders-v2`, so `failures(errors)` includes `data`. Ensure this is the only change whose new value appears in the errors. `_which_change` returns the dashboard change from the unique echo path before it checks whether `acts(change)` can cause data failures. The dashboard can be named as the cause despite its title describing an inert dashboard change.
- **Proposed fix:** Require an echoed-value match to be accompanied by a compatible mechanism or recorded changed field. If the title and changed keys are inert or incompatible, list the change for review rather than naming it.
- **How sure:** 87%
- **FACT / GUESS:** FACT that the echo return precedes the later `kinds`/`fit` selection; GUESS that this exact title is treated as inert by `acts` under all surrounding text.

## ARCHITECTURE

### A1 — File-level co-location is used as evidence that a metric can be placed
- **File and function:** `ingest/anything/assemble.py`, `_Reading._set_aside_unplaced`
- **Severity:** medium
- **Quote:** `files.get(split_name(c)[0], set()) & beside`
- **Reproduction:** Put `checkout_cpu` and `orphan_cpu` in the same telemetry file. Make `checkout` known from a span, but make no request, log line, or alert name `orphan`. The file containing `checkout` enters `beside`; the file intersection then keeps `orphan` in the readings columns despite the lack of evidence tying that owner to the incident.
- **Proposed fix:** Track placement evidence per metric owner, not merely per file. Co-location may be a weak hint, but should not satisfy the same placement rule as a request, log, alert, or known service name.
- **How sure:** 96%
- **FACT / GUESS:** FACT for the file-level keep rule; GUESS that such a file mix occurs in a particular ingestion format.

## SECURITY

### S1 — The caller scan does not apply the log injection filter
- **File and function:** `secant_court/where.py`, `_denied_caller`
- **Severity:** critical
- **Quote:** `for e in case.b.logs:`
- **Reproduction:** Use the C2 setup, but make the sole caller-side line a forged or user-controlled log message containing `403 payments permission denied`. `_listen` explicitly filters injection-marked lines, but this scan examines `case.b.logs` directly and counts any matching message. With the other C2 conditions satisfied, the forged line can cause `checkout` to replace `payments` as the named cause.
- **Proposed fix:** Apply the same injection filtering and trust policy used by `_listen` before counting caller evidence. Also require independently corroborated caller-side evidence before changing the named cause.
- **How sure:** 90%
- **FACT / GUESS:** FACT that `_denied_caller` scans raw `case.b.logs` without a visible injection check; GUESS that a chosen message is accepted by the surrounding parser and reaches this function unchanged.

## GENERALIZATION

### G1 — Operational files with answer-like keys can be discarded as answer keys
- **File and function:** `ingest/anything/sources.py`, `_answers` / `_read`
- **Severity:** medium
- **Quote:** `return not timed and (bool(keys & strong) or (bool(keys & _ANSWER_KEYS) and len(keys & _ANSWER_KEYS) * 3 >= len(keys)))`
- **Reproduction:** Name a real incident file `expected.json` and give it content such as `{"expected":"deployment records","changes":[{"id":"c1","summary":"Upgrade runtime"}]}` with no timed-record list. `_answers` sees a strong answer key and no timed list, returns `True`, and `_read` marks the entire file irrelevant instead of reading its change record.
- **Proposed fix:** Do not classify a file as an answer key from top-level keys alone. Require a stricter answer-document shape and preserve or separately inspect operational records embedded alongside answer-like fields.
- **How sure:** 92%
- **FACT / GUESS:** FACT for the classification and skip path; GUESS that a production incident folder uses this filename/content combination.

### G2 — A legitimate job table can be discarded as time-series readings
- **File and function:** `ingest/anything/assemble.py`, `_readings_shaped` / `_Reading._set_aside_unplaced`
- **Severity:** medium
- **Quote:** `if _readings_shaped(rows): del self.found.tables[name]`
- **Reproduction:** Provide a table with three rows and columns `timestamp`, `duration_ms`, and `exit_code`, with numeric values in the latter two columns. `_readings_shaped` finds a time-like column, two numeric columns, and zero named columns; it returns true. `_set_aside_unplaced` deletes the table from `found.tables`, even if it is the incident’s job-run evidence.
- **Proposed fix:** Identify telemetry tables using explicit schema or stronger structural evidence. Do not remove a table from the evidence set solely because it has a timestamp and numeric columns.
- **How sure:** 98%
- **FACT / GUESS:** FACT for the predicate and deletion; GUESS that downstream job-run interpretation would otherwise use this particular table.

## PERFORMANCE

No finding.

## REGRESSION RISKS

### R1 — Failed-file rollback does not restore existing dictionary values or `sample_files`
- **File and function:** `ingest/anything/sources.py`, `_keep` / `_restore` / `_read`
- **Severity:** medium
- **Quote:** `for k in [k for k in now if k not in was]: del now[k]`
- **Reproduction:** Start with an existing key in one of the saved dictionaries. During `_read_text`, overwrite that existing key and then raise an exception. The broad catch calls `_restore`; it deletes newly added keys but does not restore the overwritten value from the saved copy. `sample_files` is not included in `_keep` at all, so entries added there during a failing read are not rolled back either.
- **Proposed fix:** Restore dictionary contents from the saved snapshot, not just remove new keys; include `sample_files` and any other mutated state. Prefer parsing into temporary per-file state and committing only after successful completion.
- **How sure:** 91%
- **FACT / GUESS:** FACT for `_restore`’s behavior and the omitted field; GUESS that a particular parser path mutates an existing key before raising.

### R2 — Broad exception handling can silently turn parser defects into missing evidence
- **File and function:** `ingest/anything/sources.py`, `_read`
- **Severity:** medium
- **Quote:** `except (RecursionError, MemoryError, Exception) as why:`
- **Reproduction:** Cause `_read_text` to raise an ordinary programming exception while processing an otherwise valid incident file. `_read` catches it, marks the file corrupted, and continues judging the remaining folder without the file. The result contains no surfaced indication that this was an internal parser failure rather than corrupt input.
- **Proposed fix:** Catch only expected input/parser exceptions. Surface unexpected exceptions as an ingestion error that blocks a cause judgment or clearly requires review.
- **How sure:** 99%
- **FACT / GUESS:** FACT for the catch-and-continue behavior; GUESS that a specific valid file triggers an unexpected parser exception.

## NEW FAILURE SCENARIOS

### N1 — A future route change can win through an echoed value
- **File and function:** `secant_court/where.py`, `_the_change` / `_which_change`
- **Severity:** critical
- **Quote:** `if len(echo) == 1:`
- **Reproduction:** Use onset `2026-04-10T09:00:00Z`. Record a route change at `09:02:00Z`, with old value `/v1/orders` and new value `/v2/orders`. Give the service new own data errors mentioning `/v2/orders`; make the service the clear telemetry lead with its own new errors. The unique echo path returns this future change. Since it is within the 600-second skew and not labeled as a remedy, `_the_change` adds no caveat. Its explanation starts with “its own error lines,” allowing `sure=True`; the later change can be named at HIGH confidence.
- **Proposed fix:** Reject all post-onset changes as causes unless there is independent timestamp correction evidence.
- **How sure:** 93%
- **FACT / GUESS:** FACT for the selection and confidence logic; GUESS that `_changes_near` includes the two-minute-later record.

### N2 — The answer-key heuristic can discard a real change list stored in an answer-named file
- **File and function:** `ingest/anything/sources.py`, `_answers`
- **Severity:** medium
- **Quote:** `bool(keys & strong)`
- **Reproduction:** Put a real change record under `expected.yaml` with top-level keys `expected` and `changes`, and no timed-record list detectable by `_answers` (for example, change records without `at`, `time`, `ts`, `timestamp`, `start`, or `fired_at`). The strong `expected` key makes `_answers` return true; `_read` skips the file.
- **Proposed fix:** Validate answer-key structure beyond a single top-level key, and do not discard files that also contain operational records.
- **How sure:** 91%
- **FACT / GUESS:** FACT for the predicate and skip behavior; GUESS that a downstream change parser would accept the example record.

### N3 — A single-owner unrelated sample set is retained rather than set aside
- **File and function:** `ingest/anything/assemble.py`, `_Reading._set_aside_unplaced`
- **Severity:** medium
- **Quote:** `len(unplaced) < len({split_name(n)[0] for _, n, _ in self.found.samples})`
- **Reproduction:** Have a known `checkout` span and only one sample owner, `orphan`, with no colocated known-owner file and no request, log, or alert naming `orphan`. Since the unplaced-owner count equals the total sample-owner count, the condition is false and all `orphan` samples remain.
- **Proposed fix:** Remove all unplaced owners; record an explicit no-usable-samples state if that removes everything.
- **How sure:** 99%
- **FACT / GUESS:** FACT that the samples remain in the method; GUESS that downstream consumers use them to rank a service.

### N4 — A numeric job table with no text status can disappear before job evidence is used
- **File and function:** `ingest/anything/assemble.py`, `_readings_shaped`
- **Severity:** medium
- **Quote:** `return bool(timeish) and len(numeric) >= 1 and len(named) <= 1`
- **Reproduction:** Supply three job rows with columns `at`, `runtime_seconds`, and `attempt`, all populated numerically. The `at` field is time-like; the other two columns are numeric; there are no named columns. The function returns true and the caller deletes the table as an unplaced readings layout.
- **Proposed fix:** Use explicit telemetry recognition and preserve tables that can represent jobs or other incident evidence.
- **How sure:** 97%
- **FACT / GUESS:** FACT for the classification; GUESS about the downstream job-table consumer.

### N5 — A dashboard change with a matching value can be selected for a data failure
- **File and function:** `secant_court/where.py`, `_which_change`
- **Severity:** medium
- **Quote:** `c, v = echo[0]`
- **Reproduction:** On the affected service, record `summary="Show the new dashboard"`, `before='title: "old-view"'`, and `after='title: "orders-v2"'`. Give the service own new errors containing `cannot parse orders-v2`, with no other change echoing that value. The unique echo return selects the dashboard change before mechanism compatibility is checked, although the title is inert and the failure is a data failure.
- **Proposed fix:** Make a value echo corroborate a compatible mechanism; do not let an echoed string alone override an inert or incompatible change.
- **How sure:** 86%
- **FACT / GUESS:** FACT for the early echo return; GUESS about the exact inert classification of the title in a larger real-world summary.

## COULD NOT JUDGE

The supplied material does not show `_changes_near`, `_own_errors`, the complete ingestion path from `found.samples` and `found.tables` into telemetry and job evidence, or the confidence-band constants and final decision mapping. Those are needed to verify the post-onset change-selection assumptions, the injection-filtering behavior of `_own_errors`, and the downstream incident impact of discarded or retained data.

================ PART 2: DATA PIPELINES ================

## CORRECTNESS

**C1**
- **File and function:** `secant_court/parts.py`, `_made_up`
- **Severity:** medium
- **Quote:** `now > max(mine) and now - statistics.median(mine) >= 0.5 * missing`
- **Reproduction:** On each of the last seven days, let parts A, B, and C each total 100. Today A totals 0, B totals 200, and C totals 100; the report and ledger both say 300. For B, `rest` is C, so `missing` is 1, the historical `mine` values are all 1, and `now` is 2. The condition passes, setting `parts_hard = True`; if the table has one producer, `_total_alone` names that job as a likely cause. This can be a legitimate shift in sales from A to B, not a compensating fault.
- **Proposed fix:** Treat this comparison as evidence of a changed allocation, not proof of a fault. Require independent evidence of corruption before setting `parts_hard` or naming a producer; otherwise return an insufficient-evidence result without a root.
- **How sure:** 99%
- **FACT:** The arithmetic and state changes are visible; whether the constructed shift represents a legitimate business event is the reproduction premise.

**C2**
- **File and function:** `secant_court/parts.py`, `_split`
- **Severity:** critical
- **Quote:** `and len(set(sizes)) == 1:`
- **Reproduction:** Give an upstream table with three category values on five earlier days, two values on one earlier day, and only two today because a normally present category has disappeared. Keep the report and ledger totals equal, all jobs successful, and the table’s other checks within their normal ranges. `_split` rejects the dimension because the earlier category counts are not identical; `parts_disagree` finds nothing. With those preconditions, `observe.false_alarm` can reach its “independent ledger agrees and no job failed” closing and return a HIGH-confidence false alarm.
- **Proposed fix:** Do not require an identical number of categories every day. Compare the intersection of historically recurring categories, and treat variable historical category counts as uncertainty rather than as evidence that the dimension is unusable.
- **How sure:** 90%
- **FACT:** `_split` rejects this input on the stated condition. The HIGH-confidence closure depends on the stated preconditions, including no other check finding an anomaly.

## ARCHITECTURE

**A1**
- **File and function:** `secant_court/court.py`, `_total_alone`
- **Severity:** medium
- **Quote:** `pkg.update(no_cause(), outcome="TOTAL_AGREES_PARTS_DO_NOT" if case.parts else "LEDGER_MAY_REPEAT_THE_REPORT", band="LOW", confidence=0.35 if root else 0.3, verdict="LIKELY_CAUSE" if root else "INSUFFICIENT_EVIDENCE", root=root,`
- **Reproduction:** Trigger `parts_hard` on a table with one producer. `_total_alone` sets `root` to `job:<producer>` and `verdict` to `LIKELY_CAUSE`, but `no_cause()` clears cause-related fields and this update does not repopulate them. The resulting package can have a non-null `root`, `root_summary=None`, no suspect for that root, and no corresponding cause chain.
- **Proposed fix:** Represent this lead as a proper suspect with supporting evidence and populate all root-dependent package fields consistently. If that cannot be done, return an insufficient-evidence result without a root.
- **How sure:** 97%
- **FACT:** The update and `no_cause()` call are visible. Downstream effects depend on consumers of the package schema.

## SECURITY

**S1**
- **File and function:** `secant_court/parts.py`, `parts_disagree`
- **Severity:** high
- **Quote:** `found.append(f"{table}.{column} has no rows for {', '.join(gone)} today`
- **Reproduction:** Use a category column whose values are sensitive identifiers, such as `customer-secret-4821`, with one such category absent today and present on every prior day. If the detector reports it, the raw value is inserted into the finding text, which `_total_alone` places in the package’s `why` and `severity.reason`.
- **Proposed fix:** Redact or generalize category values before constructing finding text; do not rely on SQL identifier quoting to sanitize output values. Add an output-level test using sensitive-looking category values.
- **How sure:** 72%
- **GUESS:** The interpolation is visible, but whether a later layer reliably redacts these particular package fields is not shown.

## GENERALIZATION

**G1**
- **File and function:** `secant_court/parts.py`, `_split`
- **Severity:** medium
- **Quote:** `return name, at, number or "rows", {d: days[d] for d in [*past, day]}`
- **Reproduction:** Create one table with two VARCHAR dimensions. The first has a stable 3-value split and ordinary shares; the second has a stable 4-value split and one historically recurring category missing today. Arrange the columns so the first dimension appears first in `b.columns(table)`. `_split` returns the first dimension that qualifies, so `parts_disagree` checks its ordinary shares instead of checking the anomalous dimension.
- **Proposed fix:** Evaluate all qualifying dimensions, rank them by useful history and coverage, and report a finding if any dimension has a robust anomaly. Cap findings to avoid flooding the package.
- **How sure:** 94%
- **FACT:** The function returns immediately on the first qualifying column.

## PERFORMANCE

**P1**
- **File and function:** `secant_court/parts.py`, `_split` and `_made_up`
- **Severity:** medium
- **Quote:** `for name, kind in b.columns(table):`
- **Reproduction:** Use a path with many eligible tables, each wide enough to have many VARCHAR and numeric columns, and a large snapshot. `_split` runs an aggregate query for each VARCHAR column after a single `b.ctx.spend()` check per table. When a missing part is found, `_made_up` can run another full-table aggregate for each numeric column, with no visible `spend()` check in that loop. The per-column scans can exceed the intended query or time budget.
- **Proposed fix:** Bound the number of candidate dimensions and measures; check the context budget before each query; consider computing multiple candidate aggregates in one scan. Record an explicit “not checked within budget” outcome.
- **How sure:** 93%
- **FACT:** The query loops and visible budget checks are shown. Actual scan cost depends on snapshot size and the behavior of `RunContext`.

## REGRESSION RISKS

**R1**
- **File and function:** `secant_court/observe.py`, `false_alarm`
- **Severity:** high
- **Quote:** `if case.ran_again: return dict(confidence=0.85, band="HIGH", why=...)`
- **Reproduction:** Build an otherwise ordinary case with a report/ledger match, successful jobs, and a part missing today; also set `case.ran_again` true. `false_alarm` returns at this branch before calling `parts.parts_disagree`. The new parts check therefore cannot stop this HIGH-confidence closure, even if the table has the missing part and the total matches only because another part grew.
- **Proposed fix:** Run the parts and witness checks before any false-alarm early return, including the recovered-by-itself branch. A rerun should not override contradictory evidence in the inputs.
- **How sure:** 90%
- **FACT:** The early return precedes the added parts checks.

## NEW FAILURE SCENARIOS

**N1**
- **File and function:** `secant_court/parts.py`, `_split`
- **Severity:** medium
- **Quote:** `days.setdefault(str(d), {})[str(part)] = (n, float(total or 0))`
- **Reproduction:** On the same day, include both a SQL NULL category and a literal category whose value is the string `None`. Both become the dictionary key `"None"`. Whichever grouped row is processed last overwrites the other’s count and amount; later part and share comparisons use corrupted aggregates.
- **Proposed fix:** Preserve null as a distinct key, for example with a tagged tuple or a dedicated sentinel, and avoid using display strings as internal grouping keys.
- **How sure:** 97%
- **FACT:** Both values are converted with `str()` and stored under the same key.

**N2**
- **File and function:** `secant_court/parts.py`, `parts_disagree`
- **Severity:** medium
- **Quote:** `whole = sum(v for _, v in today.values()) or 0.0`
- **Reproduction:** Use a table with signed amounts, such as refunds and charges, whose daily net total is zero or near zero. The share calculation then divides by `whole or 1`, producing a share based on 1 rather than on a meaningful total. A group can consequently appear to have an extreme share despite no useful net-share comparison being defined.
- **Proposed fix:** Detect non-positive or near-zero denominators and skip share-based conclusions for those days; use a suitable gross-amount or count-based measure only when its semantics are valid.
- **How sure:** 91%
- **FACT:** The denominator fallback is visible. The exact finding depends on the supplied historical shares and amounts.

**N3**
- **File and function:** `secant_court/parts.py`, `_held_twice`
- **Severity:** medium
- **Quote:** `if n and extra >= 0.2 * n and got.get(False, (0, 0))[1] == 0:`
- **Reproduction:** Use a legitimate event table where two distinct events have identical values in every stored column—for example, two valid same-amount transactions with no unique event ID. Make at least 20% of today’s rows part of such identical pairs, with no identical rows in earlier days. `_held_twice` counts the extra identical rows, returns the table as a “held twice” witness, and `repeats_the_report` sets `parts_hard = True`.
- **Proposed fix:** Require a stable event identifier or additional independent evidence of duplicated ingestion before treating identical rows as proof. Otherwise describe this only as a duplicate-shaped pattern and keep the result uncertain.
- **How sure:** 95%
- **FACT:** The test defines duplicates by all table columns and does not establish that identical rows are invalid events.

**N4**
- **File and function:** `secant_court/observe.py`, `ledger_in_doubt`
- **Severity:** medium
- **Quote:** `(e.get("node") in pipeline or not _LEDGER_WORDS.search(e["msg"])) and _WORK_LEFT.search(e["msg"])`
- **Reproduction:** Let the ledger be far from its own history. Add an external finance log on the incident day saying, “ledger is still closing; report rows are missing.” The first log selection can assign this as `said`, but the work-left search excludes it because its node is not a pipeline job and its message contains a ledger word. With no other qualifying work-left log, the code can treat the ledger doubt as strong rather than honoring the explicit report-work warning.
- **Proposed fix:** Evaluate the work-left pattern independently of whether a log mentions the ledger, and distinguish “ledger incomplete” from “report input work incomplete” using parsed evidence rather than this exclusion.
- **How sure:** 84%
- **FACT:** The stated message matches the visible regexes and is excluded by the visible predicate; the final package outcome depends on the remaining incident evidence.

**N5**
- **File and function:** `secant_court/parts.py`, `_split`
- **Severity:** medium
- **Quote:** `if name == at or kind != "VARCHAR": continue`
- **Reproduction:** Put a stable 3-value region column before a stable 5-value product column in the table schema. Give regions ordinary shares but make one product’s share collapse today while the total still matches the ledger. `_split` chooses region first and never evaluates product, so the product-level discrepancy is not reported.
- **Proposed fix:** Inspect multiple candidate columns rather than stopping at the first qualifying split; use a principled selection or ranking rule that considers coverage and anomaly strength.
- **How sure:** 93%
- **FACT:** The first qualifying column is returned immediately.

## COULD NOT JUDGE

I would need the complete diff from the previously audited version, the implementations of `Bundle` and `RunContext` (especially redaction, query-budget enforcement, and table/date handling), the telemetry detail schema used by `_place_frame`, the package/claims consumers of these new outcomes, and independently reproducible end-to-end runs for the reported builder results.
