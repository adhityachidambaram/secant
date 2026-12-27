# Round 2 result (27 December 2026)

## What was asked
- The examiner's first and second reports: a list of deploys stopped Secant from looking for the faulty service (round 1 scored 60, the
  same as main, because every fix sat behind that switch). Priya's target is now 100 on the examiner's exam.
- The coordinator added outside claim 2: an edit made after the run that wrote the number was blamed, sure and wrong.

## How it was judged
- Hypotheses and what would prove each wrong were written first (ROUND2_PLAN.md), then new outages were recorded on seeds never used
  (live 30201 to 30203, plain faults 33001 to 33011): 112 cases.
- Every case is scored four ways: no deploy list, three harmless deploys elsewhere, the same plus a deploy on the faulty service five
  minutes before (the deploy is the cause), and the same plus a harmless deploy on the faulty service four hours before.
- Warehouse fixes were judged on incidents built on unused seeds (9201, 9311, 9312, 9313).

## Results on the fresh outages (right answers)
| Deploy list | Before round 2 | After | Sure and wrong |
|---|--:|--:|--:|
| None | 98 of 112 | 100 of 112 | 0 |
| Harmless deploys elsewhere | 16 of 112 | 99 of 112 | 0 |
| Deploy on the faulty service, just before | 8 of 99 | 82 of 99 | 0 |
| Old harmless deploy on the faulty service | 3 of 99 | 86 of 99 | 0 |
| **Together** | **125 of 422** | **367 of 422** | **0** |

- The deploy made just before is named as the cause in 79 of the 85 cases where the right service is found. Measured over all 99, that is
  82, below the 9 in 10 I set beforehand.
- The old harmless deploy on the faulty service was never named.
- Kubernetes pod names in measurements and logs with no traces: 2 more right in every version.

## Warehouse fixes
- A change made after the run that wrote the number (50 fresh cases): the late edit was named 16 times before, 0 after; right answers 34 → 46.
- A change made after the run: judged alone (the rule switched off and on in the same version): late edit named 17 → 0, right 33 → 46.
- A step that cannot be run again on the copy (95 fresh cases on two seeds): the guilty change was wrongly ruled out 16 times before, 0
  after. Right answers only 58 → 61: where the copy could in fact rerun the step, the old answer was right and the new one now says the
  test could not run, and then a harmless edit is named at LOW (29 of 95).
- 293 and 350 other fresh warehouse incidents: no answer changed.

## Checks that nothing else got worse
- Older outage tests (2,352 cases): exactly as before (977 of 1,008 known faults right, 8 of 434 healthy systems blamed, 0 sure and wrong).
- Full test suite: 807 passed.

## Tried and taken out
- A second cause only with a sign of its own (trouble in requests that never reach the first): it lost 2 real second causes, and my outages
  show the false second names only 2 times in 86, so it could not be judged. The examiner's 29 of 130 needs outages of another shape.

## Still failing
- 55 of 422: two faults at once (only one named, or the deploy on the other one not listed), missing data, and alerts at the wrong time.
- A harmless edit is still named at LOW in 29 of 95 warehouse cases where the guilty change cannot be tested.
- Not touched yet (round 3): false comfort when nothing was compared, the ledger never doubted, thin history, shared words as evidence,
  edits that hide each other, log lines that aren't real writes, a wrong map or clock.

## Scoring changes made during the round (before the final runs)
- The fairness check reads Kubernetes pod names and the pod label, so 20 cases it had marked "can't tell" are judged normally.
- Where no answer is certain, a change named as the cause is judged by the service it changed.
- "Extra cause named" counts every other service listed as plausible, not only confirmed ones.
