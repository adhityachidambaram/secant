# Seventh final test: kinds written down before the second change for unfamiliar kinds (27 December 2026)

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
- One change: signs for faults that move no reading far, and a moment for them where there is no alert.
  - From the requests: a request asks others more than before, requests stand still far longer than ever, requests fail at several askers right after one service answered (`secant_court/paths.py`).
  - From the logs: a service writes far more without reporting trouble (`secant_court/said.py`). A line that says how often it was written keeps that number (`ingest/anything/assemble.py`).
  - From the readings: memory or disk that is never given back, more processor time for one request (`secant_court/telemetry.py`, `signs.py`).
  - What one service causes at another is counted for the first one. A clear rise of a reading is never overruled by these signs, and none of them alone makes an answer certain.
  - Without an alert, the moment from which such a sign is seen best is taken as the start (`secant_court/detect.py`).
- The older weights are unchanged. The new ones were learned by `SECANT_RESEARCH/benchmarking/train_quiet_signs.py` from the opened tests (seeds below 7000) and the public recordings: `SECANT_RESEARCH/reports/quiet_signs.json`.
- The code before the change is 3ac9ccf. The change is frozen at the commit that adds this section.
- **Known to the designer:** the four brand-new kinds were chosen, and their code read, before the change was made. No recording of them existed, and no limit was set with them in mind. So the test shows whether the signs carry over to faults they were not built on. It doesn't show how Secant does on faults its designer never heard of.
