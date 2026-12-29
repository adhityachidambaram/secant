# What the network may learn from, and what is kept aside

Written on 28 December 2026, 08:53 IST, before the first training run. `split.py` holds the same rules as code, and every script takes them from there.
Nothing from one incident is ever on two sides: a recording, all its thinned and damaged copies, and all repeats of the same fault in the same service go together.

## Sources

| Source | Outages | Licence | Made by | Use |
|---|--:|---|---|---|
| Drawn systems in `SECANT_RESEARCH/reconstructed_incidents/systems` | 1,862 | the project's own | recorded here, all opened before | learning and choosing |
| Breaking kit recordings, rounds 1 to 5, with their base recordings | 449 | the project's own | recorded here, all opened before | learning (rounds 0 to 4) and choosing (round 5) |
| RCAEval RE1, RE2, RE3 (Zenodo 14590730) | 735 | CC BY 4.0 | Pham and others | Online Boutique and Sock Shop: learning. Train Ticket: choosing |
| Simulated outages (`simulate.py`) | as many as useful | the project's own | drawn by a program, not measured | learning only |
| **Final live test** (`final_live.py`, seeds 50001 to 50216) | 216 | the project's own | recorded for this test alone | **kept aside, opened once** |
| **TeaStore** (Zenodo 23787391) | 17 + 24 scenarios, several runs of each | CC BY 4.0 | authors of "Detecção de erros e localização de causas em microsserviços" | **kept aside, opened once** |

Not used: Eadro (no licence in its record), AIOps 2022 (uploaded again by somebody other than its makers), LEMMA-RCA (its licence allows no changed copies), and everything in `secant-audit/`.

## The three sides

1. **Learning.** Drawn systems, kit rounds 0 to 4, RCAEval on Online Boutique and Sock Shop, simulated outages. Never a kind of fault from the list below.
2. **Choosing.** Which model, which size, which settings. It holds things the learning side has never met:
   - 16 whole kinds of fault: poison_item, memory_spike, disk_slow, cache_stampede, slow_replica, growing_scan, deadlocks, cut_answers, hot_key, bloated_request, oom_restart, write_errors, lock_convoy, stale_config, cert_errors, queue_overflow
   - a whole system: Train Ticket in RCAEval
   - kit round 5, and the drawn systems with seeds from 8000 on (known kinds and healthy systems)
3. **Final.** Six kinds of fault that exist nowhere else (a frozen process, handles that run out, a breaker stuck open, a job inside the service, one account in five, a quota per second), in larger systems than any before (10 to 18 services), with known kinds, two faults at once and healthy systems. And TeaStore, a system nobody here has read. Opened once, after the candidate is frozen, with and without missing evidence.

After choosing, the chosen model is fitted again on sides 1 and 2 with the same settings. Then the final test is opened once. No change after that.

## Fairness

- Today's weights have learned from nearly everything on side 2. So on side 2 they are compared with a copy of today's method that was fitted on side 1 only. Only the final test compares with today's weights as they are.
- The simulator holds no fault that is the same as one of the 16 kinds or the six final kinds, and no copy of an outage named in the examiner's reports.
- I wrote the simulator and the final live test myself, so they share my idea of how systems fail. TeaStore doesn't, and the examiner's exam doesn't.

## What counts as a win, fixed now

On the final live test, inside the whole of Secant with full evidence:
- more outages right than today's version, with p below 0.05 in a paired test (exact McNemar);
- no more answers that are sure and wrong, and no more healthy systems accused;
- no loss on TeaStore beyond chance, and no loss on thinned evidence.

Anything less is reported as not proven.
