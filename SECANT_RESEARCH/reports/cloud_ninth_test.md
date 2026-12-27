# Ninth final test: results (opened once, 27 December 2026)

> Kept on the team's main under a new name. The cloud session ran this test on 27 December 2026 with seeds 9000 to 9139, on main as it stood then (3ac9ccf). That machine's own ninth test later took those seed numbers, so these recordings are kept as seeds 19000 to 19139 (`third_test.py --test cloud_ninth`). The text below is as written then; its case names, which started at s9000, now start at s19000.


- Plan: `SECANT_RESEARCH/ninth_test_plan.md`, written before the change. Code frozen at 603740b; the code before the change is 6611bf2. Recordings: seeds 9000 to 9139.
- 140 systems: 56 of eight known kinds, 28 of four brand-new kinds (`lock_convoy`, `stale_config`, `cert_errors`, `queue_overflow`), 28 of four kinds studied after earlier tests (`fan_out`, `connection_churn`, `bad_rows`, `cache_stampede`), 28 healthy.
- It judged one change for a service whose answers make its askers fail (`bad_rows`): name it when two of its askers show it, and never be certain about an asker that fails right after it answered well.

## Results
| Group | With the alert: before → after | Without any alert: before → after |
|---|---|---|
| Known kinds (56), right | 56 → 56 | 56 → 56 |
| Brand-new kinds (28), right | 26 → 26 | 18 → 18 |
| Studied kinds (28), right | 13 → 13 | 4 → 4 |
| Named and wrong, all groups | 8 → 8 | 5 → 5 |
| Certain and wrong, all groups | 3 → 0 | 3 → 0 |
| Healthy (28), named | 1 → 1 | 0 → 0 |

- Every changed answer: three `bad_rows` systems where Secant named an asker of the store with certainty; after the change it still names that asker, but not with certainty, and says to check the store's answers. The same three with and without the alert.
- The store itself was never named: in these systems the store had one asker failing this way, so the two can't be told apart from the requests.
- By kind (with the alert): `bad_rows` 3 of 7 right before and after, certain and wrong 3 → 0; `connection_churn` 0 of 7 (a limit: no reading shows it); `fan_out` 4 of 7; `cache_stampede` 6 of 7.

## Decision
- The plan's rule says a change counts as a win only if more answers are right. None are, so by its own rule this test does not show a win.
- What it does show: the only answers that changed were three wrong ones that lost their certainty, with and without the alert, and nothing else moved. Whether to keep it is Priya's choice (asked on Dec 27).
