# Fourth final test: kinds written down before any change for hanging requests (27 December 2026)

- Written after the third test was opened, and before Phase 3 (detection) or any change aimed at requests that hang.
- Seeds from 4000 on. Nothing is recorded until the change it is meant to judge is frozen, with its commit named here.

## Brand-new kinds (in no earlier test, learned from by nothing)
| Kind | What breaks | Where |
|---|---|---|
| `gc_pauses` | the service stops all work for a moment, again and again (as a garbage collector does) | any service |
| `creeping_delay` | every answer takes a little longer than the one before, for as long as the fault lasts | any service |
| `fan_out` | the service asks every one of its callees in every request, twice, where it used to ask some of them | a caller |
| `connection_churn` | the service opens a new connection for every call and never reuses one | a caller |

## Also recorded
- `hangs_some`, the weakest kind of the third test: studied after the third test opened, so on the fourth it shows whether a change helped, not how Secant does on unseen kinds.
- Eight known kinds and healthy systems, as in the third test.

## What it judges (added before recording)
- Phase 3: the detector for bundles without an alert (`secant_court/detect.py`, limits in `secant_court/detect.json`), frozen at the commit that adds this section, together with everything before it.
- Seeds 4000 to 4104: by `seed % 15`, the four kinds above, hanging requests, the eight known kinds and two healthy kinds.
- Scored two ways: with the Alertmanager webhook (as the third test was), and without any alert, where the moment comes from the detector.

## Rule
- The kinds above may not be changed after this file is committed. A change for hanging requests is judged on the fourth test, with the kinds of this file.
