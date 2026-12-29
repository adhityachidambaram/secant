# Builder package for 35c16ef (secant-round5.zip)

Not merged, not pushed. 57 patches on team main eca814e. The last reviewed version was e4dba7d; answers to its findings R1 to R3 are in ../../e4dba7d/builder-answer.md.

## Files here
- diff_since_e4dba7d.patch: everything changed since round 4, recordings left out; no author names or emails.
- diff_code_since_main.patch: the code changes (secant_court, ingest, tests) against public main.
- key_files.txt: source and test files changed since e4dba7d.
- make_h24.py: my warehouse cases for report 7 (two faults that cancel, a ledger from the same rows, no ledger).
- make_h12.py: ledger cases, now with a real fault on a day when the ledger is unfinished and a line says so.
- test_unfinished_ledger_page.py: report 8's crash, as a test. It fails on round 4 and passes here.
- agent_sweep.py: runs the whole program (`python3 -m agent --level 2`) on many folders and counts stops.
- guard_run.log: the guard set on 932c05f (the code before the last two small commits).

## What changed since e4dba7d
1. Report 8's crash: the answer for "report and ledger disagree, and the ledger is in doubt" gave its next check as a bare sentence, and the approval page stopped on it. Next checks are now always in the page's shape (check, if yes, if no). The same was done for the new answers below.
2. Report 7 item 1 (parts.py): a total that agrees with the ledger is not enough when one of its parts (a country, a currency) is gone today though it was there on every earlier day, or, with a week of history, its share is far from every earlier day. And when the report is far from its own past and the ledger only agrees, the ledger doesn't confirm it; rows held twice today, and never before, name the table.
3. Report 7 item 2: without a ledger, a usual-looking day is "nothing to compare with" (INSUFFICIENT_EVIDENCE, NOTHING_TO_COMPARE), never FALSE_ALARM. The same when the only lead is that the page showing the number looks unusual.
4. Report 7 item 3 (claims.py, where.py): "X was the first to leave its usual range, at T" only when X has a reading out of range, at a time of its own, earlier than every other listed place. Otherwise the sentence says what the reading shows.
5. R1, R2, R3: see ../../e4dba7d/builder-answer.md.

## How I ran things
- `python3 -m pytest -q` → 808 passed.
- `GUARD_TMP=/tmp/guard_new KIT_WORKERS=3 python3 SECANT_RESEARCH/breaking_kit/guard_all.py --code .` on 932c05f → GUARD: pass.
- Fresh outages: `make_cases.py --recordings round6/recordings --base round6/base --cases /tmp/c6 --deploys --round3 --words --values --everyday`, then `run_kit.py --code <version> --cases /tmp/c6` for main, round 4 with the crash fix, and this version. Per-case results are in SECANT_RESEARCH/breaking_kit/round6/results/.
- Fresh warehouse: `python3 -m bench.suite build --out /tmp/dw9623 --seed 9623 --n 3 --groups classes,false_alarms`, `make_h24.py --incidents /tmp/dw9623 --out /tmp/h24f`, `run_h3.py --cases /tmp/h24f`.
- Whole program: `agent_sweep.py <code> 9 "/tmp/c5/*" "/tmp/h12g/*" "/tmp/h24f/*" "/tmp/dw9623/0*_*"` → 174 folders run to the end on both round 4 with the fix and this version (7 more were answer-key files picked up by the pattern, not cases).

## Results (mine, not the examiner's)
| | Main | Round 4 + crash fix | This |
|---|--:|--:|--:|
| Right, of 1,256 fresh outage cases | 110 | 989 | 1,046 |
| Sure and wrong | 3 | 40 | 4 |
| Two faults that cancel in the total, found (of 12) | 0 | 0 | 12 |
| Ledger from the same rows, not called fine (of 12) | 0 | 0 | 12 |

## What I am least sure of
- parts.py picks the first text column with 2 to 12 values a day as the "parts", and the first number column as the amount. In my generated warehouses that is a country-like code; in a real one it could be a status or a flag. A part that vanishes is reported either way.
- The "ledger only repeats the report" rule fires when the report is 1.6 times its usual level or more, or below its inverse. A genuine big day with an honest ledger now gets "can't confirm", not "all is well".
- The share rule was given a week's history after a healthy day was accused on the fresh warehouse set, so that one row is shaped by the set it is judged on.
- The value rule now ignores plain words. A real setting whose value is an ordinary word ("database", "file") can no longer name its change by value; its title and keys still count.
- The 4 sure-and-wrong outage answers: a harmless change whose title alone fits the failure kind, named at MEDIUM. Round 3b did the same; not fixed.
