# Round 1 result (27 December 2026)

## What was asked
- Fix the six weak spots from REPORT.md, and judge every fix only on outages recorded after the fixes were written.

## How it was judged
- Rule written before the test (ROUND1_PLAN.md): keep a fix only if its own weak spot gains on the fresh cases, nothing else gets worse, and sure-and-wrong answers do not rise.
- Fresh test: 124 new cases (66 live recordings on new seeds, 11 new plain faults, damaged 18 ways), recorded after the code was written.
- Each fix was switched on alone and all together (`ablate.py`), and checked against the older tests (`guard.py`, 2,352 cases).

## Results on the fresh cases
| Version | Right | Sure and wrong |
|---|---|---|
| Before round 1 | 99 of 124 | 0 |
| Kept fixes (busy day, pod names, second cause) | 107 of 124 | 0 |

- Healthy systems: 12 of 14 → 14 of 14.
- Pod names: 5 of 6 → 6 of 6.
- Two causes at once: 0 of 12 named both → 5 of 12.
- Older tests: exactly the same as before (977 of 1,008 known faults right, 8 of 434 healthy systems blamed, 0 sure and wrong).
- Full test suite: 807 passed.

## Taken out
- Late alert: its own weak spot was already 6 of 6 on fresh cases.
- Logs only: no gain.
- Dead database: +1 on fresh cases, but on the older tests it blamed the quiet callee of a buggy service (977 → 974).

## Still failing (17 of 124)
- 7 with two causes still name one.
- 8 name the wrong service, unsure: mostly a cause outside the bundle, a dependency outage, or missing data.
- 2 name nothing where a cause could be found.

## Found after the test (round 2 starts here)
- The examiner (report 1, on main) showed that a list of deploys turns off the search for the faulty service. Checked in the code and reproduced. This is the top weak spot for round 2.
