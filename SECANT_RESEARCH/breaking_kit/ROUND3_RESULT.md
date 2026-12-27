# Round 3 result, first part (28 December 2026)

## What was asked
- Examiner report 3: round 2 found many more faulty services but was sure too early, so it scored 54, level with main. Sure-and-wrong
  answers rose from 11 to 21 of 253. The coordinator asked to undo that harm first, keeping the gains, then go on with round 3's list.

## A flaw in my own kit, found and fixed
- The kit handed each case's answer file to Secant along with the evidence, and Secant read parts of it as a recorded change. Every kit number
  before round 3 is affected. The numbers below are measured with the fix.
- My kit also counted only HIGH answers as sure. The examiner counts MEDIUM too, and so does the kit now.

## How it was judged
- A fresh set recorded after the changes were written (seeds 30401 to 30403 and 35001 to 35011): 112 outages, each in up to ten versions: no
  deploy list, harmless deploys elsewhere, the guilty deploy on the faulty service, an old harmless one there, a harmless one there ten
  minutes before, a guilty and a harmless one together, the guilty one with its time three hours off, missing, or three minutes late, and a
  healthy system whose alert threshold was lowered. 924 cases.
- Live outages include faults that start in one service and show in another.
- The same cases were run with main (eca814e), round 2 and the new version.

## Results on the fresh outages
| Version of the deploy list | Main | Round 2 | New |
|---|--:|--:|--:|
| None | 80 of 112 | 89 | 100 |
| Harmless deploys elsewhere | 15 of 112 | 89 | 100 |
| Guilty deploy on the faulty service | 6 of 99 | 77 | 85 |
| Old harmless deploy on it | 9 of 99 | 82 | 90 |
| Harmless deploy on it ten minutes before | 9 of 99 | 8 | 43 |
| Guilty and harmless together | 5 of 99 | 77 | 82 |
| Guilty deploy, time three hours off | 5 of 99 | 3 | 85 |
| Guilty deploy, no time | 5 of 99 | 3 | 85 |
| Guilty deploy, recorded late | 5 of 99 | 3 | 85 |
| Healthy, alert threshold lowered | 1 of 7 | 7 | 7 |
| **All** | **140 of 924** | **438** | **762** |
| **Sure and wrong (MEDIUM or HIGH)** | **11** | **140** | **9** |

- The 9 sure-and-wrong answers are one outage, wrong in each of its nine versions.
- A harmless deploy on the faulty service ten minutes before: where the service's own errors give another reason it is no longer named; where
  the service says nothing it is still named, at LOW (50 of 99).
- The changed alert threshold is named as the likely reason in 7 of 7.

## Warehouse fixes
- No comfort without a comparison (fresh seed 9314, 204 cases whose number cannot be compared): "no incident" given 8 times before, 0 after;
  right answers 135 → 142. The same 204 as built: no answer changed.
- Late-recorded changes (fresh seed 9317): round 2 cleared the guilty change when it was only logged late (right 6 of 48); now the published
  number decides, and 48 of 48 are right, as with main.

## Checks that nothing else got worse
- Older outage tests (2,352 cases): MEDIUM-or-HIGH wrong answers main 8, round 2 8, new 5; right answers equal or better than both.
- Full test suite: 807 passed.

## Taken out or set aside
- A cap for thin history: the version before it was never sure and wrong on thin history in its fresh test, so there was nothing to measure.
- Round 2's rule that ruled out any change recorded after its job's run: replaced, as above.

## Still open
- Two outages at once, the ledger never doubted, thin history, shared words as evidence (beyond the deploy rule), edits that hide each other,
  log lines that are not real writes, a wrong map or clock.
