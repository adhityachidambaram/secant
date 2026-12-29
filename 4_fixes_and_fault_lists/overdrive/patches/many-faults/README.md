> The patch files in this folder are for round 8. For round 9 use ../round10-on-round9/.
# Many faults at once, and faults that only show together (gaps 2 and 3)

- **Applies to:** round 8, after which-number (its tests use that patch).
- **What was wrong:**
  - The search stopped at three undos. With four or more faults it named one or a few.
  - Two changes that only do harm together were never both named: undoing either one repairs the number, so Secant saw a choice between them.
  - When only a part was named, the answer could still read "closed" and "verified".
- **What it does now:**
  - Each change alone and each two together are replayed. From those, the total of every group of up to 12 changes is worked out, and the best 60 groups are replayed in full.
  - A group that reaches the ledger to the cent is believed. One that only comes near is not.
  - Two changes that each repair the number, and together do no more, are both named.
  - Edits that hide each other are found also beside other faults.
  - When it can't settle every fault, it says who is named, what that explains, how much is still open and which changes could explain it. Such an answer is no longer closed.
- **Files:** repair.py, trial.py, decide.py, case.py, drift.py, tests/test_many_faults.py.

| Held-back cases (seeds 9000 on) | Round 8 right | With all six patches |
|---|--:|--:|
| 3 to 10 faults, exact ledger | 4 of 48 | 44 of 48 |
| Two changes harmful only together, alone or beside a third | 0 of 12 | 12 of 12 |
| Edits that hide each other, wholly or in part, alone or beside others | 26 of 36 | 36 of 36 |
| 1 to 5 faults, ledger off by 0.05% | 19 of 32 | 23 of 32 |

- "Right" means that every fault is named and nothing else.
- The four misses of the first row are 10 faults beside 2 agreed edits. The answer there is LOW and says what is open.

| Days made to fool it (opened cases, 80 days) | Round 8 | With all six patches |
|---|--:|--:|
| Every fault named, no hidden part (30 days, 1 to 3 faults beside 6 to 8 agreed edits) | 16 | 29 |
| Wrong name at HIGH or MEDIUM, with a hidden part no edit explains (40 days) | 7 | 0 |

- **Still open:**
  - In 32 earlier days of the same kind, 5 had a wrong name at HIGH or MEDIUM, 1 of them at HIGH. Round 8 had 5, 2 at HIGH. So this is better, not gone.
  - A ledger that's a little off can't tell five faults apart: the answer is LOW and names what it can.
  - More than 12 changes that each move the number are not searched whole.
- **Cost:** at most 6.6 seconds a case here, against 4.7 before. Ten faults take about 160 replays.
- The shares of more than six faults are worked out from single and paired replays, not from every order.
- **Tried and left out:** adding up single effects (1.9% off in the middle for 6 to 8 faults), multiplying them (1.2%), multiplying pairs (0.16%). Adding pairs was 0.04% off and went in.
- All cases are made up. The examiner hasn't marked this.
