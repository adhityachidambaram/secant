# Sixth final test: kinds written down before any change for unfamiliar kinds (27 December 2026)

- Written while the fifth test was being recorded, before it was opened, and before any change to Secant aimed at failure kinds it has never seen.
- Seeds from 6000 on. Nothing is recorded until the change it judges is frozen, with its commit named in a section added here before recording.

## Brand-new kinds (in no earlier test, learned from by nothing)
| Kind | What breaks | Where |
|---|---|---|
| `cpu_steal` | every request keeps the processor busy for a few tens of milliseconds doing nothing useful | any service |
| `pool_shrink` | the service can hold only one call to each callee at a time, so its calls wait in line | a caller |
| `tail_spikes` | about one request in ten takes most of a second; the rest are as fast as before | any service |
| `log_spam` | every request writes dozens of warning lines; the work itself is unchanged | any service |

## Also recorded
- The four kinds of the fourth test (`gc_pauses`, `creeping_delay`, `fan_out`, `connection_churn`): the fourth test is opened, so on the sixth they show whether a change helped, as kinds studied after an earlier test, not how Secant does on unseen kinds.
- The eight known kinds (`slow`, `refuses`, `bug`, `lock`, `crashes`, `stopped`, `memory_leak`, `wrong_key`) and healthy systems.
- By `seed % 20`: the four kinds above, the four of the fourth test, the eight known kinds, then `nothing`, `nothing`, `busy`, `nothing`. Seeds 6000 to 6139 (7 of each).

## How it is scored
- Through the whole product, with the Alertmanager webhook and without any alert, with the frozen code and with the code before the change.
- Groups: known kinds, brand-new kinds, kinds studied after an earlier test, healthy. For each: right, named and wrong, nothing named, how often it was sure and sure and wrong.
- A change for unfamiliar kinds counts as a win only if brand-new kinds improve, no group gets worse beyond chance, healthy systems stay unblamed, and sure-and-wrong answers do not rise (the gate of `SECANT_RESEARCH/benchmarking/promote.py`).

## Rule
- The kinds above may not be changed after this file is committed.

## What it judges (added before recording)
- Two changes for failure kinds Secant has never seen, both in `secant_court/where.py`, used only where the learned signs name nothing:
  - two separate checks agree: the Phase 3 detector's first reading out of range is at the service the evidence ranks first, around the incident
  - one service alone now asks others clearly more per request than before (`secant_court/paths.py` `asks_more`, 1.5 times or more)
- Either names the service as a likely cause that is never certain.
- Frozen at the commit that adds this section. The code before the change is 6d16b5c.
- On the learning recordings (seeds below 2000), with and without an alert, neither changed a single answer: 453 of 466 faults right and 4 of 82 healthy named with the alert, 418 of 466 and 0 of 82 without, before and after.
