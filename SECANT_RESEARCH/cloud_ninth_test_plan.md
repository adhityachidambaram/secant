# Ninth final test: kinds written down before the fourth change for unfamiliar kinds (27 December 2026)

> Kept on the team's main under a new name. The cloud session ran this test on 27 December 2026 with seeds 9000 to 9139, on main as it stood then (3ac9ccf). That machine's own ninth test later took those seed numbers, so these recordings are kept as seeds 19000 to 19139 (`third_test.py --test cloud_ninth`). The text below is as written then; its case names, which started at s9000, now start at s19000.


- Written after the eighth test was opened, before the next change was made.
- Seeds from 9000 on. Nothing is recorded until the change it judges is frozen, with its commit named in a section added here before recording.

## Brand-new kinds (in no earlier test, learned from by nothing)
| Kind | What breaks | Where |
|---|---|---|
| `lock_convoy` | many requests take one shared lock for a moment, so they queue behind each other | any service |
| `stale_config` | the service reads and parses a large settings file again on every request | any service |
| `cert_errors` | some requests fail because the service presents an expired certificate | any service |
| `queue_overflow` | the service turns requests away whenever more than two are already in progress | any service |

## Also recorded
- The four kinds studied after earlier tests: `fan_out`, `connection_churn`, `bad_rows`, `cache_stampede`.
- The eight known kinds, and healthy systems.
- By `seed % 20`: the four kinds above, the four studied kinds, the eight known kinds, then `nothing`, `nothing`, `busy`, `nothing`. Seeds 9000 to 9139 (7 of each).

## How it is scored
- As the eighth test.
- The change counts as a win only if brand-new or studied kinds get more right, no healthy system is newly blamed, no group gets more answers wrong than it gains, and certain-and-wrong answers do not rise.

## Rule
- The kinds above may not be changed after this file is committed.

## What it judges (added before recording)
- One change, for a store or other service whose answers make its askers fail (as `bad_rows` does), in `secant_court/where.py` (`_answered_then_failed`) and `secant_court/paths.py` (`fails_after_good_answer`):
  - where the askers of one service now fail right after it answered them well (every call in the request succeeded and it answered last), at least 5 times and five times as often as before:
  - with two or more such askers, and the named service among them or nothing named, that service is named instead, never certain, with the reason and the check (look at its answers). One asker's own bug would not make another asker fail.
  - with one such asker, the two can't be told apart: the answer stays, but never certain, and both are given as open, with the check to make.
- `connection_churn` is not addressed: no reading a bundle holds (cpu, memory, errors, latency, workload, connections, pool) moves when a service opens a new connection for every call, and its requests take as long as before. It is recorded to confirm it stays a limit, written down in `reports/benchmark.md`.
- Frozen at the commit that adds this section. The code before the change is 6611bf2.
- On the learning recordings: no right answer changed; one wrong answer without an alert (`s0294_stopped`) went from certain to not certain.
