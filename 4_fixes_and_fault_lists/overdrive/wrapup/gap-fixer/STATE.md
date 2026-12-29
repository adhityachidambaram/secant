# Gap fixer: where things stand, 29 December 2026, 06:57 IST

- **Finished and stopped.** All fixes are saved as patches with figures before and after.
- **Not pushed, not merged,** and nothing in frontend/ or web/ is changed.
- **The examiner has marked round 10b, which holds the first 14 fixes.** It marked round 11 (with the four outage patches) lower, at 65.3 against 68.5: thin service logs. The last patch below repairs that and is not marked yet. My figures are on cases I made up or ran myself.

## What is ready, in this order (all under secant-overdrive/)

| What | Where | Whole suite |
|---|---|---|
| 14 fixes, already in round 10b | patches/round10-on-round9/ | 1,090 pass |
| 4 for outages: service logs, second outage | patches/outages-on-round10/ | 1,110 pass |
| 3 with signs learned on real systems (SECANT_POINTS) | patches/points-on-round10/ | 1,124 pass |
| 2 for written reports and short logs | patches/reports-on-round10/ | 1,137 pass |
| 1 for real systems that always move (SECANT_CALM) | patches/calm-on-round10/ | 1,153 pass |
| 1 for service logs with a change list and no readings | patches/thin-logs-on-round10/ | 1,169 pass |
| The last eleven as one git file | gapfixer/gap-fixer-on-round10b.bundle | |
| Half-finished: tables that were loaded wrong | patches/wip-damaged-tables/ | not run |
| Test cases, scripts, answers | gapfixer/lab/, gapfixer/results/ | |

## Still open

- Real outages: 31 of 68 of Amazon's are still missed. 7 of its 52 quiet stretches are still blamed.
- Reports: wordings like "88% of the CPU time goes to X" name the service that suffers.
- Enemy cases: clock faults (MD2), a crash beside a busy job (MD5), a table with one column per service (the builder's R1).
- Two or more faults among 40 or more edits: one is named. Faulty edits beside rows lost for good.
- Averages by region are not rebuilt. One 49 MB JSON file is slow.

## Next

1. The builder puts thin-logs-on-round10 on round 12 (2c9125c7; it applies); the examiner marks it, with SECANT_CALM and SECANT_POINTS on and off.
2. Repair what the marks show.
