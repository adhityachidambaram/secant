# Secant failure lab: where it stands

Stopped on 28 December 2026 at 15:25 IST, saved at 19:25 IST. **It is unfinished: a working try-out, not a final test.** Nothing in Secant was changed.

## What it is
- A maker of incidents built to make Secant fail, with its own simulator. It shares no code with Secant or its older test kit.
- The answers are kept apart from the evidence. Secant only gets a copy of one evidence folder under another name.
- Same seed, same case.

## How to run it
1. Use Python 3.13 with the packages in Secant's own `requirements.txt`.
2. In this folder:

```
python lab.py make --set first
python lab.py run --secant main=/path/to/secant --secant newest=/path/to/newest
```

- Making the first set gives 467 cases and took 80 seconds. It needs about 2 GB of disk.
- `run` marks the answers too, and writes the tables to `work/tables.md`. **This step was never tried.** Only `make --set first` was.

## What it covers

| Group | Outages | Wrong numbers in a data platform |
|---|---|---|
| One fault | 30 kinds: DNS, full disk, expired certificate, network split, Kubernetes, deadlocks and more | 22 kinds |
| Several faults, up to 10 at once | 16 kinds, 5 of them pairs that do no harm alone | 7 kinds |
| Misleading evidence | 7 kinds, planted orders among them | 4 kinds |
| Nothing wrong | 5 kinds | 3 kinds |

## What the try-out showed

| | Cases | Main: right | Main: sure and wrong | Round 7: right | Round 7: sure and wrong |
|---|--:|--:|--:|--:|--:|
| Outages | 56 | 6 | 0 | 22 | 16 |
| Wrong numbers | 62 | 47 | 4 | 46 | 4 |

- **Main names nobody in 48 of 56 outages.** A list of changes beside the outage seems to be the reason: on 23 other cases without that list, it got the same mark as round 7 in 22.
- **Round 7 often names the part that suffers,** not the one that causes it. That is most of its 27 wrong outage answers.
- **Round 7 blames someone on healthy systems:** 3 of 5 in the first try-out, 3 of 10 in the check.
- **Many faults at once:** at 5 to 10 faults, both versions find at most 3 of them.
- **Two data faults that cancel out:** both versions say all is well, 2 of 2.
- **A list entry that appears twice** (hubs): both versions blame the report itself, sure, 2 of 2.

Every kind is listed in `first-results/`.

## How far to trust this
- One or two cases of each kind is very little. Read it as a list of leads, not as a score.
- All cases are simulated. None is a recorded outage.
- An automatic check looks for a trace of the cause in each outage. Nobody has read the cases one by one, so some may be unfair. In one outage of the try-out (busy hour and batch) that check found no trace.
- One mistake of mine made the first run of wrong numbers useless. I fixed it and threw that run away. Others may be left.
- The outage makers were changed a little after the 56 cases ran, so today's code gives other cases.

## Not done
- The 467 cases were made, but no version of Secant has run on them.
- Damaged evidence (90 down to 10 percent kept, broken logs, wrong clocks): the code is written and was never run.
- Family E, the unseen mixes: not made.
- Incidents written down by others: not started.
- ADVERSARIAL_TEST_RESULTS.md and the list of the ten worst failures: not written.
- Round 8 or later: never tested here.

## Files
- `lab.py`: the runner. `lab/`: the makers (`sim.py`, `kinds.py`, `build.py`, `ware.py`), the damage (`degrade.py`) and the marking (`score.py`).
- `first-results/`: the tables, and the answers of the 118 try-out cases. Their evidence is left out because it is large. Secant's full replies were printed, not saved.
- `try-out-scripts/`: the small scripts behind the try-out. They hold paths of my computer, so they need changing before use.
