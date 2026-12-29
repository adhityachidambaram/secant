# Eighth final test: results (opened once, 27 December 2026)

> Kept on the team's main under a new name. The cloud session ran this test on 27 December 2026 with seeds 8000 to 8139, on main as it stood then (3ac9ccf). That machine's own eighth test later took those seed numbers, so these recordings are kept as seeds 18000 to 18139 (`third_test.py --test cloud_eighth`). The text below is as written then; its case names, which started at s8000, now start at s18000.


- Plan: `SECANT_RESEARCH/eighth_test_plan.md`, written before the change. Code frozen at d378be6; the code before the change is 90792eb (which already has the seventh test's change). Recordings: seeds 8000 to 8139.
- 140 systems: 56 of eight known kinds, 28 of four brand-new kinds (`hot_key`, `bloated_request`, `oom_restart`, `write_errors`), 28 of four kinds earlier tests found Secant missing (`fan_out`, `connection_churn`, `bad_rows`, `cache_stampede`), 28 healthy.
- It judged one change: a service that alone now, in clearly more of its requests than before, asks a callee again after a good answer is named as a likely cause that is never certain, where the learned signs name nothing.

## Results
| Group | With the alert: before → after | Without any alert: before → after |
|---|---|---|
| Known kinds (56), right | 56 → 56 | 56 → 56 |
| Brand-new kinds (28), right | 27 → 27 | 24 → 24 |
| Kinds missed before (28), right | 4 → 13 | 2 → 4 |
| Named and wrong, all groups | 8 → 8 | 7 → 7 |
| Healthy (28), named | 1 → 1 | 0 → 0 |
| Certain and wrong, all groups | 2 → 2 | 2 → 2 |

- Every changed answer was unnamed before and right after: `cache_stampede` 5 and `fan_out` 4 with the alert, `fan_out` 2 without. No answer got worse. Nine changes, all for the better: exact test p = 0.004.
- The one healthy system named is named by the code before the change too.

## By kind missed before (with the alert, right of 7, before → after)
| Kind | Right | Named and wrong (after) |
|---|---|---|
| `fan_out` | 3 → 7 | 0 |
| `cache_stampede` | 0 → 5 | 0 |
| `bad_rows` | 1 → 1 | 6 (2 of them certain) |
| `connection_churn` | 0 → 0 | 1 |

## Decision
- The plan's gate: more of the studied kinds right (4 → 13), no healthy system newly blamed, no group with more wrong answers, no rise in certain-and-wrong answers. **The change is kept.**
- Still missed: a store that answers with nothing to read (`bad_rows`), where Secant blames the services that asked, sometimes with certainty; and a service that opens a new connection for every call (`connection_churn`), which moves nothing Secant reads.
