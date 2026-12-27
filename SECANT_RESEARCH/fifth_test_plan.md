# Fifth final test: kinds written down before recording (27 December 2026)

- Written after the fourth test was opened, before any of its systems was recorded.
- Seeds from 5000 on. Nothing is recorded until the code it judges is frozen, at the commit that adds this file.

## What it judges
- Phases 4 to 6, which changed after the fourth test was frozen:
  - Phase 5: the dependency map in a service incident's answer (`dependency_graph`, from `secant_court/paths.py` `calls_between`)
  - Phase 6: the causal chain ordered along the calls from the named service (`court.py` `along_the_calls`)
  - Phase 4: the services weighed (`hypotheses`), unchanged, measured for the record
- And everything before it, through the whole product: raw bundle, `read_any`, `investigate`.

## Brand-new kinds (in no earlier test, learned from by nothing)
| Kind | What breaks | Where |
|---|---|---|
| `warm_up` | after the change, the service answers slowly at first and a little faster each second, until it is back to normal | any service |
| `slow_lookup` | the service waits before every call to a callee, as a slow name lookup makes it wait | a caller |
| `bad_rows` | the store answers some reads with no rows at all; its askers fail on the empty answer, the store logs nothing wrong | a store |
| `thread_leak` | the service starts a thread on every request that never ends | any service |

## Also recorded
- The eight known kinds of the third and fourth tests (`slow`, `refuses`, `bug`, `lock`, `crashes`, `stopped`, `memory_leak`, `wrong_key`).
- Healthy systems: two `nothing` and one `busy` in every fifteen.
- Seeds 5000 to 5104: by `seed % 15`, the four kinds above, the eight known kinds, then `nothing`, `nothing`, `busy`.

## How it is scored
- Through the whole product with the Alertmanager webhook, and without any alert, with the frozen code and with the code before Phases 4 to 6 changed (22f6c01, which has the dependency map but orders the chain by time).
- Groups: known kinds, brand-new kinds, healthy. For each: right, named and wrong, nothing named, how often it was sure (a likely cause at confidence 0.55 or more) and sure and wrong.
- `investigation_quality.py --seeds 5000-5104`: whether the faulty service is among the services weighed, the share of causal-chain links that are real calls, the dependency map's recall and precision, seconds and tool calls.
- `detect_services.py`: the Phase 3 detector on these systems, as stored.

## Rule
- The kinds above may not be changed after this file is committed, and nothing in Secant changes before the test is opened.
