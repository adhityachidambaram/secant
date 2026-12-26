# Third final test: results (opened once, 27 December 2026)

- Plan and frozen code: `SECANT_RESEARCH/third_test_plan.md`, commit 06d9b8f. Recordings: seeds 3000 to 3125, commit 5e16b15.
- 126 systems: 56 of eight known kinds, 28 of four brand-new kinds, 28 of the four second-test kinds, 14 healthy.
- Scored through the whole product (raw bundle → `read_any` → `investigate`), with the code before the change (Phase 2 only) and after it.

## Whole product

| Group | Before: right | After: right | Before: named wrongly | After: named wrongly | Before: certain and wrong | After: certain and wrong |
|---|---|---|---|---|---|---|
| Known kinds (56) | 54 | 54 | 2 | 2 | 0 of 44 | 0 of 42 |
| Brand-new kinds (28) | 24 | 24 | 4 | 4 | 0 of 21 | 0 of 20 |
| Second-test kinds (28) | 17 | 16 | 10 | 9 | 2 of 9 | 1 of 7 |
| Healthy (14) | – | – | 13 | 0 | 1 | 0 |

- "Certain" is the product's clear answer (confidence 0.55, the highest it gives to a service incident).
- The one answer lost: a full disk (s3100) that was named right before now gets "insufficient evidence". One wrong answer (s3082) also became "insufficient evidence".

## Every strategy, learned ranking alone (shipped weights)

| Strategy | Known (56) | Brand-new (28) | Second-test kinds (28) | Certain and wrong (all faults) | Healthy named with certainty (14) |
|---|---|---|---|---|---|
| As shipped (certain from 0.94) | 55 | 24 | 17 | 2 of 73 | 0 |
| Certain from 0.98 | 55 | 24 | 17 | 1 of 69 | 0 |
| Certain only where the evidence looks learned (pattern) | 55 | 24 | 17 | 0 of 32 | 0 |
| Certain only where it looks learned (distance) | 55 | 24 | 17 | 1 of 64 | 0 |
| Two new request signs, certain from 0.94 | 55 | 24 | 16 | 2 of 73 | 0 |
| Two new request signs, certain from 0.98 (chosen) | 55 | 24 | 16 | 2 of 70 | 0 |

## What it shows
- The naming rule is the gain: healthy systems are no longer given a cause (13 of 14 before, 0 after), at the cost of one right answer.
- The two request signs gained nothing: storm 2 of 7 and wrong reply 2 of 7 (3 of 7 without them). They stay in the code with their starting weight; training on the laptop decides their worth.
- Certainty from 0.98 halves the certain-and-wrong answers (2 → 1) without the new signs; with them it does not.
- Weakest brand-new kind: some requests hanging (3 of 7 in the ranking alone).
- The second and third tests are both opened now. A further change needs a fourth test before any new number for unseen kinds is claimed.
