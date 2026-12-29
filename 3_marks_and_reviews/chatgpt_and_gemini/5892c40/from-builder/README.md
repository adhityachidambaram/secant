# Builder package for 5892c40 (secant-round6.zip)

Not merged, not pushed. 66 patches on the new team main f62ff8f (the patches apply there on a fresh clone and give the same files). The last reviewed version was 35c16ef; answers to S1 and S2 are in ../../35c16ef/builder-answer.md, and they hold here too.

## Files here
- diff_since_round5.patch: everything changed since round 5 (rebased commit 9f0afd6), fresh results left out; no author names or emails.
- diff_code_since_main.patch: the code changes (secant_court, ingest, agent, tests) against team main f62ff8f.
- key_files.txt: source and test files changed since round 5.
- test_review_s1_s2.py: tests for S1, S2 and the summary's first line.
- v_two.py: the guilty change beside a second change that could have done it, or beside an unclear release (runs with the desk's outage_checks.py).
- make_h25.py: healthy warehouse days with one piece of evidence missing or broken.
- guard_run.log: the guard set on 91b8f97.

## What changed since round 5
1. S1 and S2 (as in round 5b): a bare number ties a change to its errors only when the error line names the setting, never a status code; a doubt from the parts or the ledger alone names no job, only proof does.
2. Report 8: an alert and a map alone name nothing.
3. Report 9, two changes that could both have done it (where.py `_which_change`, `_both`, `NAME_BOTH`): the nearer change that fits is named, the other beside it, with the check that tells them apart ("check X first by undoing it on one instance; if the errors stay, look at Y"). Never sure. A rival that is nearer to the start than the change that fits still means no change is named, as in round 5.
4. Report 9, the summary's first line (agent/graph.py `merge_court`, agent/court.py): when the Court's answer rests on a doubt about the ledger or the parts, the first line gives that doubt ("Not settled. …" or "Lead, not proven: …"), never "No active incident" or "recovered by itself".
5. Report 8: a repair that says what it did ("raise the pool", "restart", "disable the flag", "set the timeout back") and is recorded after the trouble began is listed, not named.
6. A change whose fit to the failure comes from its title alone, made more than 30 minutes before the trouble, is never named with certainty.
7. research/brief_audit_map.md (Phase 1 map) and make_thin.py (poor data; two ideas tried and not kept).

## How I ran things
- `python3 -m pytest -q` on 91b8f97: 814 passed. On the final commit: see the line at the end.
- Guard set: `GUARD_TMP=/tmp/guard_new KIT_WORKERS=3 python3 SECANT_RESEARCH/breaking_kit/guard_all.py --code .` on 91b8f97: GUARD: pass, no group worse than round 3's zip.
- Fresh outages: `make_cases.py --recordings round8/recordings --base round8/base --cases /tmp/c8 --deploys --round3 --words --values --everyday`, then `run_kit.py --code <version> --cases /tmp/c8` for main, round 4 with the crash fix, round 5 and this version. Results per case: SECANT_RESEARCH/breaking_kit/round8_results/.
- The desk's scripts (paths changed to this version): v_num2.py, v_num.py, v_echo2.py f0, v_out.py f2.

## Results (mine, not the examiner's)
| | Main | Round 4 + fix | Round 5 | This |
|---|--:|--:|--:|--:|
| Right, of 1,260 fresh outage cases | 111 | 1,054 | 1,116 | 1,116 |
| Sure and wrong | 3 | 45 | 5 | 0 |
| Guilty change named, harmless change 5 minutes nearer (two_near, of 99) | 0 | 0 | 0 | 35 |
| v_two.py: guilty named beside another change that fits, of 12 | | 0 | 0 | 9 |
| v_two.py: guilty named beside an unclear release, of 12 | | 9 | 8 | 9 |
| S1 (v_num2.py): guilty named with "(status 500)" in the errors, of 9 | | | 0 | 9 |
| R1 (v_echo2.py; v_out.py f2 without the 3-hour upgrade): harmless change named, of 84 | | | 0 | 0 |
| v_out.py f2, upgrade 3 hours before: harmless change (50 minutes before) named, of 12 | | | 0 | 9, at LOW |

## What I am least sure of
- Naming the nearer of two changes is a guess about time. When the harmless one is nearer, it is now named at LOW (the desk's "upgrade three hours before" case: the harmless change 50 minutes before is named at LOW in 9 of 12; it was the service in round 5).
- The first-line change touches agent/, where the Level 2 entry thread was also working; its work is stopped, and only `merge_court` and the quiet override in agent/court.py changed.
- The examiner's "healthy days with evidence missing or broken, a job blamed at MEDIUM" (round 5: 11 of 48) is not reproduced on my 96 cases, where every version answers alike; it may not be fixed.
- Two faults that cancel: one table and one job are named, with both parts in the reason. If the two faults sit in different tables, only one is named.
- On the final commit 5892c40: python3 -m pytest -q gives 814 passed.
