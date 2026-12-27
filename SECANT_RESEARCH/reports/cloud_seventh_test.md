# Seventh final test: results (opened once, 27 December 2026)

> Kept on the team's main under a new name. The cloud session ran this test on 27 December 2026 with seeds 7000 to 7139, on main as it stood then (3ac9ccf). That machine's own seventh test later took those seed numbers, so these recordings are kept as seeds 17000 to 17139 (`third_test.py --test cloud_seventh`). The text below is as written then; its case names, which started at s7000, now start at s17000.


- Plan: `SECANT_RESEARCH/seventh_test_plan.md`, written before the change. Code frozen at 20d7fd0; the code before the change is d357cb6. Recordings: seeds 7000 to 7139.
- 140 systems: 56 of eight known kinds, 28 of four brand-new kinds (`poison_item`, `memory_spike`, `disk_slow`, `cache_stampede`), 28 of the fourth test's kinds (studied after that test), 28 healthy.
- It judged one change: a service that alone now asks others at least twice as often per request as before is named as a likely cause that is never certain, where the learned signs name nothing.

## Results
| Group | With the alert: before → after | Without any alert: before → after |
|---|---|---|
| Known kinds (56), right | 56 → 56 | 54 → 54 |
| Brand-new kinds (28), right | 20 → 20 | 17 → 17 |
| Fourth-test kinds (28), right | 11 → 15 | 6 → 6 |
| Named and wrong, all groups | 0 → 0 | 0 → 0 |
| Healthy (28), named | 0 → 0 | 0 → 0 |
| Certain and wrong, all groups | 0 → 0 | 0 → 0 |

- Every changed answer: four `fan_out` systems, each unnamed before and right after (with the alert). No answer got worse.
- Brand-new kinds: `memory_spike` 7, `disk_slow` 7, `poison_item` 6, `cache_stampede` 0 of 7 with the alert. `cache_stampede` asks twice for only one second in three or four, so it stays under the threshold.

## Decision
- The plan's gate: more fourth-test kinds right (11 → 15), no healthy system newly blamed, no group with more wrong answers, no rise in certain-and-wrong answers. **The change is kept.**
- How sure: 4 answers changed, all for the better. That's too few to rule out chance on its own (exact test, p = 0.125), and it helps one way of failing (a service that suddenly calls others twice as much), which was studied after the fourth test. On brand-new kinds it changed nothing.
