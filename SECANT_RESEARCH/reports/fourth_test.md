# Fourth final test: results (opened once, 27 December 2026)

- Plan: `SECANT_RESEARCH/fourth_test_plan.md`. Code frozen at 62553a5 before recording. Recordings: seeds 4000 to 4104, commit 8de5a6d.
- 105 systems: 56 of eight known kinds, 28 of four brand-new kinds (`gc_pauses`, `creeping_delay`, `fan_out`, `connection_churn`), 7 of `hangs_some` (studied after the third test), 14 healthy.
- Scored through the whole product, with the code before Phase 3 (b9b2ae3) and after it (62553a5), each with and without the Alertmanager webhook.

## With the alert

| Group | Before: right | After: right | Nothing named (after) | Certain and wrong (after) |
|---|---|---|---|---|
| Known kinds (56) | 52 | 52 | 1 | 1 of 43 |
| Brand-new kinds (28) | 10 | 10 | 16 | 0 of 10 |
| Hanging requests (7) | 5 | 5 | 0 | 0 of 1 |
| Healthy (14) | named in 0 | named in 0 | – | – |

- The detector is used only without an alert, so these are the same before and after, as planned.

## Without any alert

| Group | Before: right | After: right | Nothing named (after) | Certain and wrong (after) |
|---|---|---|---|---|
| Known kinds (56) | 0 | 53 | 2 | 1 of 41 |
| Brand-new kinds (28) | 0 | 4 | 24 | 0 of 3 |
| Hanging requests (7) | 0 | 6 | 0 | 0 |
| Healthy (14) | named in 0 | named in 0 | – | – |

- Before Phase 3, a bundle with no alert got the last moment it held as the time of the alert, and so no answer at all.

## By brand-new kind (with the alert / without)
| Kind | Right with the alert | Right without |
|---|---|---|
| `creeping_delay` | 7 of 7 | 4 of 7 |
| `gc_pauses` | 3 of 7 | 0 of 7 |
| `fan_out` | 0 of 7 | 0 of 7 |
| `connection_churn` | 0 of 7 | 0 of 7 |

## What it shows
- Without an alert, Secant now finds the moment itself and names the faulty service in 63 of 91 faults, and nothing in 14 of 14 healthy systems.
- Brand-new kinds are the weakness: a service that asks all its callees twice, or one that opens a new connection for every call, moves no reading far enough to be seen, with or without an alert. Secant names nothing there rather than something wrong.
- This test is opened now. A change for these kinds needs a fifth test.
