# Where the training stands

Stopped on 28 December 2026 at Priya's word, in the middle of part 7 of the brief. All figures are my own. Nothing here is marked by the examiner.

## Finished, and saved elsewhere

- **Rounds 1 to 3:** `secant-training/` (results, scripts, zips). No neural network goes into Secant.
- **The signs learned on real systems:** `secant-overdrive/patches/points/`, two patches on round 7. No unseen test has checked the repaired version.

## Not finished: asking a system's own past

- **The file:** `calm-own-past.patch`. It goes on top of round 7 and the two points patches.
- **The idea:** on real systems something always moves. Secant now names a service from numbers alone only where something stands out more than it did in earlier stretches of the same system. Failing requests, new trouble in the log lines and a service that fell silent are never held back.
- **The switch:** `SECANT_CALM=off` leaves the question out.

| Checked in the whole of Secant | Outages right, before and after | Calm stretches blamed, before and after |
|---|--:|--:|
| TeaStore | 37 and 37 of 41 | 29 and 2 of 41 |
| PetShop | 33 and 33 of 68 | 7 and 7 of 52 |
| Hotel Reservation | 86 and 83 of 200 | 4 and 3 of 10 |
| My 240 recordings | 135 and 135 of 192 | 15 and 15 of 48 |

- **It costs 3 outages** on Hotel Reservation.
- **With a quarter of the evidence left:** TeaStore 32 of 41 outages right, 12 of 41 calm stretches blamed; my recordings 118 of 192 and 10 of 48. There is no figure from before the change to hold these against.
- **It won't help at the bank.** In a trial outside Secant, no bar cleared the bank's false alarms (92 of 114) without losing many real outages.
- **The bar was chosen on these same systems,** so the figures flatter it.
- **Not done:** no tests of its own, `SECANT_CALM` isn't in the settings page (so one of Secant's document tests should fail), Secant's own tests and the older cases were not run with it, and no unseen test. Don't merge it as it is.

## Cut off: the comparison of six kinds of model

- **Written:** the scripts for all six: today's Secant, plain rules, networks only, causal reasoning only, a hybrid, and the best mix. They are in `scripts/` (`af.py` and `af_eval.py`; `odset.py` builds the common set).
- **Checked:** the sequence and graph networks pass their errors back rightly.
- **Only one quick try ran,** the plainest network, on part of the common set and one start: `results/network_first_try.txt`. It got 23 of 41 on TeaStore, 4 of 68 on PetShop and 18 of 200 on Hotel Reservation, and blamed nearly every calm stretch. That is no fair result for networks yet.
- **Not run:** the sequence and graph networks, causal reasoning, the hybrid and the mix. There is no winner to name.
- **The common set** was built for 11 of 14 sources. The bank's, the three shops' and the older cases' were cut off. It is too big for this folder and lies only on my cloud computer, which doesn't keep files for good. `odset.py` can build it again.

## Not started

- The tests with evidence lost by cause, and confidence, time and memory for each model.
- `NEURAL_NETWORK_EVALUATION.md` and `HYBRID_ARCHITECTURE_REPORT.md`.
