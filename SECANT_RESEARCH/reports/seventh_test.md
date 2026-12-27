# Seventh final test: results (opened once, 27 December 2026)

- Plan: `SECANT_RESEARCH/seventh_test_plan.md`, its kinds written before the change. Code frozen at 256d008; the code before the change is 3ac9ccf. Recordings: seeds 7000 to 7139 (57176e8).
- 140 systems: 56 of eight known kinds, 28 of four brand-new kinds (`poison_item`, `memory_spike`, `disk_slow`, `cache_stampede`), 28 of the fourth test's kinds (studied after that test), 28 healthy.
- It judged signs for faults that move no reading far, and a moment for them where there is no alert.

## Results
| Group | With the alert: before → after | Without any alert: before → after |
|---|---|---|
| Known kinds (56), right | 54 → 54 | 51 → 52 |
| Known kinds, named and wrong | 1 → 1 | 4 → 4 |
| Brand-new kinds (28), right | 20 → 20 | 17 → 16 |
| Brand-new kinds, named and wrong | 1 → 1 | 0 → 1 |
| Fourth-test kinds (28), right | 17 → 26 | 7 → 21 |
| Fourth-test kinds, named and wrong | 4 → 0 | 2 → 2 |
| Healthy (28), named | 3 → 3 | 0 → 1 |
| Certain and wrong, all groups | 2 → 2 | 2 → 3 |

"Certain" is a likely cause at confidence 0.55 or more.

## By kind (right, of 7)
| Kind | From | With the alert | Without any alert |
|---|---|---|---|
| `cache_stampede` | brand-new | 0 → 0 of 7 (wrong 1 → 1) | 0 → 0 of 7 |
| `disk_slow` | brand-new | 7 → 7 of 7 | 7 → 7 of 7 |
| `memory_spike` | brand-new | 7 → 7 of 7 | 7 → 6 of 7 (wrong 0 → 1) |
| `poison_item` | brand-new | 6 → 6 of 7 | 3 → 3 of 7 |
| `connection_churn` | fourth test | 6 → 6 of 7 | 2 → 2 of 7 (wrong 2 → 2) |
| `creeping_delay` | fourth test | 7 → 7 of 7 | 5 → 6 of 7 |
| `fan_out` | fourth test | 3 → 7 of 7 (wrong 1 → 0) | 0 → 7 of 7 |
| `gc_pauses` | fourth test | 1 → 6 of 7 (wrong 3 → 0) | 0 → 6 of 7 |

## Every answer that got worse
All three are in the runs without an alert:
- `s7018_busy` (healthy): three slow answers within two seconds, on a machine that was busy, were taken for a service that stands still. It was named, at 0.55.
- `s7101_memory_spike`: a few answers that waited at another service outweighed the faulty one.
- `s7093_stopped`: wrong before and after. The new signs raised its confidence from 0.45 to 0.55.

## Decision
- With an alert the change passes the plan's gate. Without one it doesn't: a healthy system is newly blamed, brand-new kinds gain nothing and one is newly wrong, and one more wrong answer is certain.
- Both belong to one change, so **the change isn't taken over as it was frozen**. The published engine stays as it is.
- What was learned, for a later change judged on a test not yet opened: a service stands still only where it happens again and again, not in one short burst; and a new sign must never raise the certainty of an answer, not only never make it certain alone.
