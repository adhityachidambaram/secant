# Builder package for a7b515a (secant-round7.zip)

Not merged, not pushed. 72 patches on team main f62ff8f (they apply there on a fresh clone and give the same files; they also apply together with
secant-platform-five.zip in either order). Nothing in frontend/ is changed. Answers to the desk's findings on round 6: ../../5892c40/builder-answer.md.

## Files here
- diff_since_round6.patch: everything changed since round 6 (5892c40), fresh results left out; no author names or emails.
- diff_code_since_main.patch: the code changes (secant_court, ingest, agent, report, tests) against team main f62ff8f.
- key_files.txt: source and test files changed since round 6.
- make_h26.py: two faults that cancel, each in its own table, and honest days of the same shape.
- h26_run.py: runs one version on make_h26 cases (python3 h26_run.py <version> <cases>).
- test_report_10.py: the result file and a day that isn't settled.
- guard_run.log: the guard set on the round 7 code.

## What changed since round 6
1. Desk T1: parts.py looks at every column that splits a table into a few parts (text, ENUM, or a code with the same values every day); a part may be missing on an earlier day.
2. Desk T5: a part that grew by rows as well as by amount is a relabel, not proof of a fault.
3. Report 9, item 5: two faults that cancel, each in its own table. Shown by putting the second table back as it was the day before, on a copy: the total falls by about what the gone part adds. Both jobs named, at LOW.
4. Desk T2: a change recorded after the trouble began is never sure, and isn't named by a value the errors before its record lack.
5. Desk T3: the server's own access change near the start keeps it the cause; a line marked as an injection never counts for the caller; access-rule words count as access changes.
6. Desk T4: a repeated id, host or name from a change whose kind can't make the failures is never sure; a change that can make them comes first.
7. Desk T6, T7: part names masked; job-run tables kept, not taken for readings.
8. Report 10, item 1: a day that isn't settled is no false alarm in the result file; the server's page says "Impact not known"; nothing is offered to fix; the share of right test answers isn't shown beside a doubt.

## How I ran things
- `python3 -m pytest -q` on the code: 817 passed. On round 7 and the platform zip together: see the line at the end.
- Guard set: `GUARD_TMP=/tmp/guard_new KIT_WORKERS=3 python3 SECANT_RESEARCH/breaking_kit/guard_all.py --code .`: GUARD: pass; every group as in round 6.
- Fresh outages: round 9 recordings (seeds 31001 to 31003, 43 recordings), `make_cases.py ... --deploys --round3 --words --values --everyday`, then `run_kit.py` for main, repaired round 4, round 6 and this version.
- Fresh warehouse: `bench.suite build --seed 9651 --n 6 --groups classes,false_alarms,outage_shapes,real_project`, then make_h26.py and the desk's make_claims.py, run with h26_run.py and the desk's honest_run.py.
- The desk's scripts from ../../5892c40/repro, paths changed: v_ext1, v_ext2, v_ext3, v_quote, v_text, files_claims, v_rest (P() changed to stub `_splits`), v_num, v_num2, v_two, v_out f2.
- The whole program (`python3 -m agent --level 2`) on 87 warehouse cases: no stop.

## Results (mine, not the examiner's)
| | Main | Round 4 + fix | Round 6 | This |
|---|--:|--:|--:|--:|
| Right, of 1,229 fresh outage cases | 105 | 955 | 1,006 | 1,006 |
| Sure and wrong | 5 | 29 | 2 | 2 |
| Two faults that cancel in two tables, both named, of 24 (fresh) | | | 0 | 18 |
| Cancelling faults beside a gap day or another text column, closed as fine, of 48 (fresh) | | | 48 | 0 |
| Honest relabel, a job named, of 24 (fresh) | | | 23 | 1 |
| Harmless change recorded 2 to 9 minutes after the start, at MEDIUM (desk, seen) | | | 3 of 9 | 0 |
| Server's access change, caller blamed (desk, seen) | | | 27 of 45 | 0 |
| Harmless repeated id, host or word, at MEDIUM (desk, seen) | | | 23 of 27 | 0 |

## What I am least sure of
- T2: the later harmless change is still named at LOW in 3 of 9 (rate-limit cases, where errors of the same kind without its value came first).
- The result file keeps the alert's own severity level on a day that isn't settled, because the schema has no "unknown"; the rationale says "Impact not known". A dashboard that reads only the level would still show the alert's claim.
- Report 10 items 2 to 6 are not in this version: the guilty number that round 6 no longer names, a setting's name and number meeting by chance, healthy days left open, an id column summed as money, an unfinished ledger blamed at MEDIUM. The T4 rule may already lower some chance matches to LOW; not measured.
- The cross-table check replays the report with the second table put back; it needs one row per part and day in that table (a rate, a surcharge). A second table with many rows per part isn't checked.
- On round 7 and secant-platform-five.zip together: python3 -m pytest -q gives 944 passed, 1 skipped.
