# Seventh final test: kinds written down before the second change for unfamiliar kinds (27 December 2026)

> Kept on the team's main under a new name. The cloud session ran this test on 27 December 2026 with seeds 7000 to 7139, on main as it stood then (3ac9ccf). That machine's own seventh test later took those seed numbers, so these recordings are kept as seeds 17000 to 17139 (`third_test.py --test cloud_seventh`). The text below is as written then; its case names, which started at s7000, now start at s17000.


- Written after the sixth test was opened and its change taken back, before the next change was made.
- Seeds from 7000 on. Nothing is recorded until the change it judges is frozen, with its commit named in a section added here before recording.

## Brand-new kinds (in no earlier test, learned from by nothing)
| Kind | What breaks | Where |
|---|---|---|
| `poison_item` | requests for one item in every fifty always fail; every other request works | any service |
| `memory_spike` | every request takes tens of megabytes for a moment and gives them back | any service |
| `disk_slow` | every query on the store waits on a slow disk, reads and writes alike | a store |
| `cache_stampede` | every few seconds the service's cache empties, and for the next second it asks its callees twice for everything | a caller |

## Also recorded
- The four kinds of the fourth test (studied after that test), the eight known kinds, and healthy systems.
- By `seed % 20`: the four kinds above, the four of the fourth test, the eight known kinds, then `nothing`, `nothing`, `busy`, `nothing`. Seeds 7000 to 7139 (7 of each).

## How it is scored
- As the sixth test: through the whole product, with and without an alert, with the frozen code and with the code before the change; groups known, brand-new, studied, healthy.
- The change counts as a win only if brand-new kinds or studied kinds get more right, no healthy system is newly blamed, no group gets more answers wrong than it gains, and certain-and-wrong answers do not rise.

## Rule
- The kinds above may not be changed after this file is committed.

## What it judges (added before recording)
- One change, in `secant_court/where.py`, used only where the learned signs name nothing: a service that alone now asks others at least twice as often per request as before (`secant_court/paths.py` `asks_more`, threshold 2.0, the same doubling that lets one measure name a cause). It names that service as a likely cause that is never certain.
- This is the part of the sixth test's change that found `fan_out`, with the threshold raised from 1.5 to 2.0, because on the sixth test a healthy system reached 1.5. The part that only added wrong answers (two checks agreeing) is left out.
- Frozen at the commit that adds this section. The code before the change is d357cb6.
- On the learning recordings, with and without an alert, it changed no answer.
