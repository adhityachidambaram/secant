# Gemini (gemini-3.5-flash-lite) on round 10, 3e80cb5e, 29 Dec 2026. Shortened only in the "win back" and example parts; every point and mark is kept.

## USUAL MARK (run 185d3d64cca14bf7b415505ee5bdb111): 85/100
1. 15/20: -2 hardcoded window constants (RIVAL_WINDOW, TRIGGER, AFTER_SKEW, LATE) in where.py fail on novel outage profiles; -3 RCAEval and other real tests rely on rules derived from prior lookups (docs/benchmarks.md).
2. 17/20: -1 service ordering falls back to static matching when call edges are ambiguous (court.py around line 190); -2 replay limited to three undos (docs/benchmarks.md; no longer true in round 10).
3. 18/20: -2 confidence of unsettled answers miscalibrated on unfamiliar families.
4. 16/20: -2 two conflicting ledgers or ambiguous dates sometimes settled at MEDIUM (court.py around line 140); -2 missing rows or interleaved regional partitions misattribute causes (parts.py around line 35).
5. 19/20: -1 benchmark proofs scattered over several files.
BIGGEST WEAKNESS: Reliance on pre-tuned heuristics and window constants for complex causal chains limits generalization to truly unseen outage patterns.
THREE FIXES: dynamic, distribution-aware windows in where.py (+4); deeper replay past three combined undos (+3); several hypotheses when ledgers or reports conflict (+3).
NOT CHECKED: live behaviour on production data warehouses.

## STRICT MARK (run c11d77da91034431a5c44a914b88d115): 51/100 (its own deductions give 48)
1. 10/20: -2.5 "The faulty service came first in 118 of 125 in Sock Shop and 97 of 125 in Train Ticket."; -2.5 "A disk counter of session-db, silent most of the time, jumps now and then and leads its list in 81 of the 90 failures."; -2 court.py `_cannot_tell(case, pkg)` gives up when no single undo fits; -1 wide tables of readings not read; -2 observe.py `a.get("kind") == "value_mismatch"` bails out of the false-alarm check, so an honest business change is blamed.
2. 5/20: -3 "Without it, 129 answers are settled and wrong: a failed job gets blamed for an error that names something else." (string overlap); -3 "Two faults that hide each other are still closed as fine at HIGH when no row is lost"; -3 court.py `verify_text` only checks that ids exist, not that the sentence follows from them; -2.5 "Every claim is filled in from stored evidence. A missing id turns it UNVERIFIED"; -3.5 court.py `_fingerprint` leaves out library versions and environment.
3. 10/20: -3 "one is settled on at MEDIUM instead of leaving it open"; -3 "Unsettled ones on families the learning never saw are right less often than they say, and there are only 19 of them."; -2 `_cannot_tell` gives no direction; -2 uncalibrated confidence still shown as numbers.
4. 13/20 (deductions add up to 10): -3.5 "missing data 80 of 173 right; alert at the wrong time 53 of 93; dependency outage 18 of 27"; -3 "Three in ten days with a fifth of the rows missing go unnoticed, and more than half of the slow drifts."; -2.5 "contradictory data 30 of 40; cause ended before its symptoms 40 of 54"; -1 court.py `b.ctx.make_room_for(len(b.metrics))` as a fixed limit.
5. 13/20: -3 README commands depend on the shipped fixtures; -2 "Excel, Word, PDF, HTML and SQLite files are not read, and the refusal doesn't name the file."; -2 "Five dashboards for the team" need a fragile local build.
CLAIMS I DON'T BELIEVE: "Cause named: 618 of 663 (93.2%)" (try a Kafka and Flink incident without tables); the MEDIUM choice between two explanations (try currency and tax together); "Faulty service named first: 362 of 375 (96.5%)" (add random clock drift and late logs); "Against a ledger, Secant saw every fault... A drift of 0.2% a day in a noisy report shows after nine days" (weekly seasonal data); "the independent ledger agrees and no job failed" (ledger and report both tampered with).
KILLER CASE: revenue_report on 2027-01-15, ledger 105000.00 equal to the report, all jobs SUCCESS, one commit "Refactor tax calculation rounding to 4 decimal places", log "Tax rounding adjustment applied successfully." Its answer: a developer skims fractions of cents. (This desk: the files don't prove that, so it is not a fair case.)

## AUDIT SINCE ROUND 9 (run 7d4bd1ea9c124657ad5914e2cf67961f)
- C1, bundle.py `_read_the_ledger_in_the_reports_unit`, high: `ratios = sorted(self.ledger[d] / shown[d] for d in past)` divides by zero when a day's total is 0.0. Sure 99%, FACT. (Wrong: the line before keeps only days with `shown[d]` not zero.)
- A1, parts.py `_volume_explains`, medium: `rows = counts[day] / statistics.median(before)` with a zero median. Sure 95%, FACT. (Wrong: `if counts.get(d)` drops zeros.)
- G1, bundle.py `_find_the_column_the_alert_is_about`, low: fixed tolerance 0.0051 matches unrelated columns of very small numbers. Sure 90%.
- RR1, bundle.py `_read_what_the_queries_read`, medium: every query is parsed at every start. Sure 90%.
- NFS1, observe.py `ledger_in_doubt`, high: `if ledger_today >= now:` returns None, so a ledger that is too high is never doubted. Sure 85%. (Older code, not in this diff, by design.)
- SECURITY, PERFORMANCE: No finding.
- COULD NOT JUDGE: the schemas inside snapshot.duckdb and all log formats that references.py handles.
