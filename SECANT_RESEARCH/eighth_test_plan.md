# Eighth final test: kinds written down before the repair of the third change (27 December 2026)

- Written after the seventh test was opened and its change did not pass, and before anything was repaired. What went wrong there was known by then: `SECANT_RESEARCH/reports/seventh_test.md`.
- Seeds from 8000 on. Nothing is recorded until the change it judges is frozen, with its commit named in a section added here before recording.

## Brand-new kinds (in no earlier test, learned from by nothing)
| Kind | What breaks | Where |
|---|---|---|
| `slow_replica` | one of three or four copies behind the same name is slow, so one request in three or four waits | any service |
| `growing_scan` | a list that is never cleaned is walked on every request, so each request works longer than the one before | any service |
| `deadlocks` | some writes block each other, wait for part of a second and fail | a store |
| `cut_answers` | some answers break off before their content, with a good status | any service |

## Also recorded
- The four kinds of the seventh test (studied after that test), the eight known kinds, and healthy systems.
- By `seed % 20`: the four kinds above, the four of the seventh test, the eight known kinds, then `nothing`, `nothing`, `busy`, `nothing`. Seeds 8000 to 8139 (7 of each).

## How it is scored
- As the seventh test: through the whole product, with and without an alert, with the frozen code and with the published code (3ac9ccf); groups known, brand-new, studied, healthy. "Certain" is a likely cause at confidence 0.55 or more.
- The change counts as a win only if brand-new kinds or studied kinds get more right, no healthy system is newly blamed, no group gets more answers wrong than it gains, and certain-and-wrong answers do not rise. Both ways, with and without an alert, have to pass.

## Rule
- The kinds above may not be changed after this file is committed.
- Every attempt is counted: the sixth and the seventh test each turned a change for unfamiliar kinds down. This is the third attempt, and its report says so.
