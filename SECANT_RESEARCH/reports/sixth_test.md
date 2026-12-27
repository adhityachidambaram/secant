# Sixth final test: results (opened once, 27 December 2026)

- Plan: `SECANT_RESEARCH/sixth_test_plan.md`, written before any change for unfamiliar kinds. Code frozen at 8f0cfb8; the code before the change is 6d16b5c. Recordings: seeds 6000 to 6139 (d2ac568).
- 140 systems: 56 of eight known kinds, 28 of four brand-new kinds (`cpu_steal`, `pool_shrink`, `tail_spikes`, `log_spam`), 28 of the fourth test's kinds (studied after that test), 28 healthy.
- It judged two new ways to name a service that the learned signs leave unnamed: two separate checks agreeing on it, and a service that alone asks others more per request than before.

## Results
| Group | With the alert: before → after | Without any alert: before → after |
|---|---|---|
| Known kinds (56), right | 54 → 54 | 52 → 52 |
| Brand-new kinds (28), right | 11 → 11 | 10 → 10 |
| Brand-new kinds, named and wrong | 1 → 2 | 1 → 1 |
| Fourth-test kinds (28), right | 10 → 14 | 5 → 7 |
| Fourth-test kinds, named and wrong | 2 → 3 | 0 → 1 |
| Healthy (28), named | 1 → 2 | 0 → 0 |
| Certain and wrong, all groups | 1 → 1 | 0 → 0 |

## What each new way did (every changed answer)
- **A service that asks others more per request**: right on `fan_out` 4 times with the alert and 2 without; it also named one healthy system, where the ratio came out at exactly the threshold (1.5).
- **Two separate checks agree**: named 3 services (2 with the alert, 1 without), all wrong (`log_spam`, `connection_churn`).

## Decision
- The plan's gate asks for more brand-new kinds right, no healthy system newly blamed and no group worse. Brand-new kinds stayed at 11 of 28 and one more healthy system was blamed, so **the change is taken back** (e503bd6). Secant is as before it.
- What was learned, for a later change judged on a test not yet opened: asking more per request is a real sign (it found `fan_out`), but the threshold must be clearly above what a healthy system can show by chance; two checks agreeing added only wrong answers.
