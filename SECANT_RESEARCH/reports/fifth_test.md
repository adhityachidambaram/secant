# Fifth final test: results (opened once, 27 December 2026)

- Plan: `SECANT_RESEARCH/fifth_test_plan.md`. Code frozen at b97601b before recording. Recordings: seeds 5000 to 5104.
- 105 systems: 56 of eight known kinds, 28 of four brand-new kinds (`warm_up`, `slow_lookup`, `bad_rows`, `thread_leak`), 21 healthy.
- Judges Phases 4 to 6 (services weighed, dependency map, causal chain along the calls), with the code before them changed (22f6c01) for comparison.

## Phases 4 to 6 (84 faults)
| Measure | Before (22f6c01) | After (b97601b) |
|---|---|---|
| Faulty service among the services weighed | 79 of 84 | 79 of 84 |
| Faulty service weighed first | 71 of 84 | 71 of 84 |
| Services weighed per fault (mean) | 4.44 | 4.44 |
| Causal-chain links that are real calls | 192 of 367 (0.52) | 202 of 367 (0.55) |
| Dependency map: real calls found (recall) | 1585 of 1585 (1.00) | same |
| Dependency map: found calls that are real (precision) | 1585 of 1686 (0.94) | same |
| Seconds per investigation (median, slowest) | 0.069, 0.143 | 0.070, 0.146 |

- Ordering the chain along the calls made 10 more links real calls. Nearly half the links are still not calls: they join services that moved at the same time.

## The answers, through the whole product (the same before and after)
| Group | With the alert: right | Without any alert: right | Certain and wrong (with / without) |
|---|---|---|---|
| Known kinds (56) | 54 | 53 | 0 of 45 / 0 of 42 |
| Brand-new kinds (28) | 17 | 12 | 4 of 16 / 4 of 14 |
| Healthy (21) | named in 0 | named in 0 | – |

## By brand-new kind (with the alert / without)
| Kind | Right | Named and wrong |
|---|---|---|
| `warm_up` | 7 / 6 | 0 / 0 |
| `slow_lookup` | 7 / 5 | 0 / 0 |
| `bad_rows` | 2 / 1 | 5 / 6 |
| `thread_leak` | 1 / 0 | 0 / 0 |

## What it shows
- Phases 4 to 6 work as built: the faulty service is weighed in 94% of faults, and the dependency map finds every real call.
- The weak point is unfamiliar faults where the service at fault looks healthy itself: when a store answers with nothing to read, its askers fail and get blamed, sometimes with certainty (4 times). A thread leak barely moves any reading.
- This test is opened now.
