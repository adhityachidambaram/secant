# The six gaps, shown on Secant as it is

- Version tried: round 7 (a7b515a), 28 December 2026.
- Every case is a complete investigation, from the evidence folder to the answer. All companies and faults are made up, so the true cause is known.
- "Right" means every guilty change is named and nothing else. "Sure" means MEDIUM or HIGH.
- Scripts and every single answer: `secant-overdrive/gapfixer/` (`lab/`, `results/`).
- Status: no fix is finished. Gaps 1 to 4 are shown here by the gap fixer. **Gaps 5 and 6 are the builder's part and are not in this file yet.**

## In short

| Gap | Real? | Worst thing seen |
|---|---|---|
| 1. Does the copy behave like the platform? | yes | One step without a stored query hides the guilty change in 16 of 16 cases, and an innocent job is named, sure, in 8 |
| 2. Faults that act together | yes | Two changes that only do harm together, beside one more fault: only the extra fault is named, at MEDIUM, in 16 of 16 |
| 3. Many faults at once | yes | With 5, 7 or 10 faults, all of them are found in 0 of 144 cases |
| 4. What a number means | yes | Averages, 95th percentiles and a ledger in cents: an innocent job is named, sure, in most cases |

## Gap 1: is the replay faithful?

A guilty query change in the first step, 8 cases of each kind.

| Situation | Right | Innocent job or change named | ... and sure |
|---|--:|--:|--:|
| Nothing special (control) | 8 | 0 | 0 |
| A Python step without a stored query stands between the change and the report | 0 | 8 | 8 |
| The same, with an agreed change further down | 0 | 8 | 0 |
| The rate table was overwritten after the run | 3 | 5 | 5 |
| Late rows arrived after the run | 3 | 5 | 5 |
| The job map lacks a link that the query itself shows | 0 | 8 | 8 |
| Ties decide which of two rows is kept | 8 | 0 | 0 |

- **Why:** a step without a query keeps its old stored table. Taking the guilty change out then "changes nothing", and that clears it.
- **Also missing:** no answer says whether a replay was observed, reproduced, estimated or not verified at all.
- **Not a fault in these cases:** ties. The number still came out right. The review desk showed that TABLESAMPLE does break it.

## Gap 2: faults that act together

16 cases of each kind (8 with no agreed change beside it, 8 with 5). For every case a separate replay checked that taking out all the guilty changes gives the ledger's number.

| How the changes act | All guilty named | Only part of them | Something innocent named | Sure, but wrong or not complete | Called "restored" though part is missing |
|---|--:|--:|--:|--:|--:|
| Harmless alone, harmful together | 0 | 16 | 0 | 0 | 0 |
| The same, and one more fault | 0 | 16 | 0 | 16 | 0 |
| Each hides the other | 8 | 1 | 7 | 4 | 4 |
| Three hide each other | 9 | 0 | 7 | 4 | 4 |
| Each hides the other, and one more fault | 8 | 3 | 5 | 2 | 2 |
| Each hides most of the other | 5 | 3 | 8 | 0 | 1 |
| The same, and one more fault | 5 | 5 | 6 | 2 | 0 |
| The same, and two more faults | 0 | 4 | 12 | 0 | 0 |
| Control: one harmless guard removed, one ordinary fault | 16 | 0 | 0 | 0 | 0 |

- **Why:** each change is judged by taking it out alone, and more than 24 combinations are guessed by adding up the single effects.
- **The worst kind:** a pair that only does harm together, beside one more fault. Only the extra fault is named, at MEDIUM, in 16 of 16, and the pair isn't.
- **Correction, 28 December:** the first form of this report said that 48 of 48 such cases named part of the cause at HIGH as if it were fixed. That was wrong: a slip in my test cases made one of the two changes harmless, so Secant's answer was right there. The cases were repaired and run again, and this table holds the new figures.

## Gap 3: more than three faults

12 cases a cell. "Agreed" are changes that finance also applied, so they move the number but aren't faults.

| Guilty changes | Ledger exact, none agreed | Ledger exact, 2 agreed | Ledger 0.1% rough, none agreed | Ledger 0.1% rough, 2 agreed |
|---|--:|--:|--:|--:|
| 1 | 12 | 12 | 12 | 12 |
| 2 | 9 | 9 | 9 | 5 |
| 3 | 10 | 7 | 7 | 0 |
| 5 | 0 | 0 | 0 | 0 |
| 7 | 0 | 0 | 0 | 0 |
| 10 | 0 | 0 | 0 | 0 |

- **Why:** the engine never looks past three faults (`PRIOR` in repair.py).
- **"Restored" at HIGH while guilty changes remain:** 7 of the 144 cases with 5 to 10 faults, and 4 of the 96 with 2 or 3.
- **Cost:** 0.7 to 2.4 seconds and up to 154 MB a case. The auditor found 56 seconds and 400 MB with 150 changes.

## Gap 4: what a number means

A guilty change in 8 cases of each kind; the healthy days have none.

| The number is | Right | Innocent job named | ... and sure |
|---|--:|--:|--:|
| A sum, but a row count stands first in the table and the alert doesn't name the column | 1 | 7 | 7 |
| An average, split by region | 1 | 7 | 7 |
| An average, split by region, called "basket" | 1 | 7 | 7 |
| A 95th percentile, split by region | 1 | 7 | 7 |
| The largest order, split by region | 0 | 6 | 5 |
| A ratio, split by region | 5 | 3 | 3 |
| A sum, and the ledger is in cents on every day | 0 | 8 | 8 |
| **Healthy day**, ledger in cents on every day | 0 | 8 | 8 |
| **Healthy day**, average by region | 8 | 0 | 0 |

- **Why:** the first number in the table is taken when none is named, parts are added up whatever they are, and units are never compared.
- The auditor found more on the way in: counters read as levels, "3GB" read as 3, a ledger by region read as its last region (register/auditor.md, A5, A6, A9, B7).
