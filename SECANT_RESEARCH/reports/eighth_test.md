# Eighth final test: results (opened once, 27 December 2026)

- Plan: `SECANT_RESEARCH/eighth_test_plan.md`, its kinds written before the two repairs that followed the seventh test, and after the change they repair. Code frozen at 6c26a0c; the code before the change is 3ac9ccf. Recordings: seeds 8000 to 8139 (618cd1e).
- 140 systems: 56 of eight known kinds, 28 of four brand-new kinds (`slow_replica`, `growing_scan`, `deadlocks`, `cut_answers`), 28 of the seventh test's kinds (studied after that test), 28 healthy.
- It judged signs for faults that move no reading far, and a moment for them where there is no alert.

## Results
| Group | With the alert: before → after | Without any alert: before → after |
|---|---|---|
| Known kinds (56), right | 56 → 56 | 52 → 52 |
| Known kinds, named and wrong | 0 → 0 | 4 → 4 |
| Brand-new kinds (28), right | 22 → 25 | 15 → 22 |
| Brand-new kinds, named and wrong | 5 → 2 | 4 → 2 |
| Seventh-test kinds (28), right | 19 → 19 | 15 → 15 |
| Seventh-test kinds, named and wrong | 0 → 0 | 2 → 2 |
| Healthy (28), named | 2 → 2 | 0 → 0 |
| Certain and wrong, all groups | 1 → 0 | 3 → 1 |

"Certain" is a likely cause at confidence 0.55 or more.

## By kind (right, of 7)
| Kind | From | With the alert | Without any alert |
|---|---|---|---|
| `cut_answers` | brand-new | 2 → 4 of 7 (wrong 4 → 2) | 2 → 3 of 7 (wrong 2 → 1) |
| `deadlocks` | brand-new | 7 → 7 of 7 | 7 → 7 of 7 |
| `growing_scan` | brand-new | 6 → 7 of 7 (wrong 1 → 0) | 5 → 6 of 7 (wrong 2 → 1) |
| `slow_replica` | brand-new | 7 → 7 of 7 | 1 → 6 of 7 |
| `cache_stampede` | seventh test | 0 → 0 of 7 | 0 → 0 of 7 (wrong 1 → 1) |
| `disk_slow` | seventh test | 7 → 7 of 7 | 7 → 7 of 7 |
| `memory_spike` | seventh test | 7 → 7 of 7 | 6 → 6 of 7 (wrong 1 → 1) |
| `poison_item` | seventh test | 5 → 5 of 7 | 2 → 2 of 7 |

## Decision
- Both ways pass the plan's gate: brand-new kinds gain, no healthy system is newly blamed, no group gets more wrong than it gains, and certain-and-wrong answers don't rise. **The change is taken over.**
- It was the third attempt. The changes judged by the sixth and the seventh test were turned down.

## What to know when reading it
- **The scoring stopped once.** The first run without an alert broke off before writing any result, for both versions: `s8136_nothing` is a healthy system that wrote no log line, so the product says that nothing in it is an incident, and the scoring script couldn't take that answer. It now counts as nobody named. No engine code was changed, and the runs with the alert came out the same the second time.
- **Small numbers.** Each kind has 7 systems, so one system is 14 points.
- **Home-made systems.** The kinds are common ones, but the systems are ours.

## Not found yet
- `cache_stampede`, 0 of 7: the faulty service asks only 5 to 19% more often per request than before. In 9 of the 21 calm healthy systems of this test some service also rises by 5% or more, once by 42%, so the two can't be told apart by that alone.
- `cut_answers`, 3 of 7 missed with the alert: every broken answer still had a good status, so nothing at the faulty service looked wrong. Twice its asker was named instead.
- `poison_item`, 5 of 7 missed without an alert: in each of the five, a single request failed after the fault.
