# The six gaps, and what was done about them

- Written 29 December 2026, 00:40 IST, by the gap fixer, and brought up to date at about 01:20. It covers gaps 1 to 4 and part of the auditor's list.
- **Gaps 5 and 6 are the builder's part and are not in this file yet.**
- Two of the fixes are in round 9. The rest is ready for round 10 as patches on round 9 (patches/round10-on-round9/).
- Every case is made up. "Held-back" means that the fix was written without looking at those cases. The same person made the cases and the fixes, and **the examiner hasn't marked any of this**.
- "Right" means that every guilty change is named and nothing else. "Sure" means MEDIUM or HIGH.

## In short

| Gap | Before | After | Closed? |
|---|---|---|---|
| 1. Does the copy behave like the platform? | A step without a query hid the guilty change in every case | It's named in 10 of 12, as a LOW lead | Partly: safe now, but a lead is no proof |
| 2. Faults that act together | 26 of 48 right, none of the 12 pairs that only harm together | 48 of 48 | Yes, for two or three edits and exact ledgers |
| 3. Many faults at once | 4 of 48 right | 44 of 48 | Yes up to 8. At 10 beside agreed edits it says what is open |
| 4. What a number means | 20 of 78 right (units, averages, percentiles) | 77 of 78, of which 32 are only LOW leads | Partly |
| Several numbers in one report | 0 of 24 | 24 of 24 | Yes, when one column fits alone |
| Several ledgers, or several rows a day | 28 of 72 | 72 of 72 | Yes, for the nine kinds tried |

## Fixed later that night

| What | Round 9 | Now |
|---|---|---|
| Rates, rows or a table changed since the night (40 cases) | guilty change cleared in 32, named exactly in 6 | cleared in none, named exactly in 32 |
| Rows of other days in place of lost ones | the total was called VERIFIED | it is called an estimate |
| 2 to 10 faults of different kinds (40 nights), balance of found and wrongly named, 1 is best | 0.48 | 0.69 (0.93 with only faulty edits, 0.45 with damaged tables) |
| One faulty edit among 40 to 150 (6 days) | 0 found, one of them stopped after 100 seconds | 6 found, as LOW leads, in 33 seconds at most |
| Failing service written as a word, or in counters (36 outages) | 19 named | 36 named, all LOW |
| Dates written day first (10 exports) | read wrong in all | read right in all |

## What still goes wrong

- **Rows lost for good, or a rate table that was loaded wrong, beside faulty edits:** only the loader is named. No total can tell the edits apart.
- **Two faults among 40 or more edits:** one of the two is named, at LOW.
- **A hidden cause beside many agreed edits:** in 112 days made to fool it, 5 had a wrong name while sure, 1 of them at HIGH. Before: 12, of which 7 at HIGH.
- **A ledger that is 0.05% off:** with five faults, all are named in 2 of 8. The answer is otherwise LOW, or names a part and says what is open.
- **Two untested edits before a step without a query:** the guilty one is named in 4 of 6, at LOW.
- **Averages and percentiles split by region** are not rebuilt.
- **Still open from the auditor's list, in the parts I own:** one JSON file of just under 50 MB still takes about half a minute and 850 MB (S3).

## Tried and left out

| Idea for predicting many faults at once | Off by, in the middle, for 6 to 8 faults |
|---|--:|
| Adding up single effects (the old way) | 1.88% |
| Multiplying single effects | 1.19% |
| Multiplying effects of pairs | 0.16% |
| **Adding effects of pairs (went in)** | **0.04%** |

## Mistakes of my own that were found and corrected

- My first cases for "harmful only together" were wrong, and so was the first figure in the reproduction report. Both were repaired.
- The first form of the step-without-a-query patch broke 25 of Secant's 834 tests. The missing schema line was added.
- One of my new test days wasn't a miss of Secant: the second change did no harm that day. It was checked by a replay.

## Run it again

- Scripts: gapfixer/lab/. Answers of every run: gapfixer/results/.
- `python gap3.py <code> 9000 4 3,4,5,6,7,10 0,2 0 out.json`, `python gap2.py <code> 9000 3 out.json 0,5`, `python which.py <code> 9000 6 out.json`, `python refs.py <code> 9000 4`, `python hidden.py <code> 520 10 out.json`.
