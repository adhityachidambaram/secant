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

## What it judges (added before recording)
- The change of commit 256d008 (signs for faults that move no reading far, and a moment for them without an alert), with two repairs made after the seventh test:
  - a service stands still only if that happens in the first half of the time since the fault and in the second; one short burst is a hiccup;
  - an answer is certain only if the belief is enough with the quiet signs and without them, so they never add to certainty.
- The weights of the quiet signs were learned again, now with the seventh test's systems among them. The older weights are unchanged.
- The kinds above were chosen for being common in operation. They and their code were known to the designer while the repairs were made; no recording of them existed.
- Known and accepted before opening: on the opened tests a quiet sign that overrules the plain ones is right 24 times and wrong 6 times.
- Frozen at commit 6c26a0c, engine mark `696451f451a682c9`. Compared with 3ac9ccf.
