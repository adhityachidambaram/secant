# Eighth final test: kinds written down before the third change for unfamiliar kinds (27 December 2026)

> Kept on the team's main under a new name. The cloud session ran this test on 27 December 2026 with seeds 8000 to 8139, on main as it stood then (3ac9ccf). That machine's own eighth test later took those seed numbers, so these recordings are kept as seeds 18000 to 18139 (`third_test.py --test cloud_eighth`). The text below is as written then; its case names, which started at s8000, now start at s18000.


- Written after the seventh test was opened, before the next change was made.
- Seeds from 8000 on. Nothing is recorded until the change it judges is frozen, with its commit named in a section added here before recording.

## Brand-new kinds (in no earlier test, learned from by nothing)
| Kind | What breaks | Where |
|---|---|---|
| `hot_key` | requests for one item in every ten wait on a held row; every other request is as fast as before | a store |
| `bloated_request` | the service builds megabytes of request for every call it makes | a caller |
| `oom_restart` | memory climbs fast on every request until the service is killed and starts again, over and over | any service |
| `write_errors` | some writes fail with a disk error; reads work | a store |

## Also recorded
- Four kinds that earlier tests found Secant missing, studied after those tests opened: `fan_out` and `connection_churn` (fourth test), `bad_rows` (fifth), `cache_stampede` (seventh).
- The eight known kinds, and healthy systems.
- By `seed % 20`: the four kinds above, the four studied kinds, the eight known kinds, then `nothing`, `nothing`, `busy`, `nothing`. Seeds 8000 to 8139 (7 of each).

## How it is scored
- As the seventh test: through the whole product, with and without an alert, with the frozen code and with the code before the change; groups known, brand-new, studied, healthy.
- The change counts as a win only if brand-new or studied kinds get more right, no healthy system is newly blamed, no group gets more answers wrong than it gains, and certain-and-wrong answers do not rise.

## Rule
- The kinds above may not be changed after this file is committed.

## What it judges (added before recording)
- One more way to name a service, next to the seventh test's (asking others at least twice as often per request), and used in the same place only, where the learned signs name nothing: a service that alone now, in clearly more of its requests than before, asks a callee again after that callee already answered well (`secant_court/paths.py` `asks_again`). A retry after a failure does not count.
- Threshold: 0.15 of its requests, both as a share now and as a rise on before. On the learning recordings the largest rise of any healthy system was 0.07.
- It is meant for a service that asks twice only now and then (as `cache_stampede` does) and for one that asks twice every time (`fan_out`). It does nothing for `connection_churn` or `bad_rows`; those are recorded to show what is still missed.
- Frozen at the commit that adds this section. The code before the change is 90792eb.
- On the learning recordings, with and without an alert, it changed no answer.
