# Two patches: outages told in a report, and a few picked log lines

They go on top of round10-on-round9 (in round 10b), outages-on-round10 (4) and points-on-round10 (3), in this order.
Whole suite: 1,137 pass, 1 skipped. No new package. assemble.py changes in four small places (`_about_services` branch in `write`, `_speaks_of_services`).

1. **0001, written reports (R2).** New `ingest/anything/story.py`.
   - "09:14Z CFG-77 deployed: ..." in a note becomes a change, "cache logs: ..." becomes a log line, both with their time. Before, only the time was kept.
   - What the writer tried on a copy, believes or concludes is set aside, never used as an answer.
   - A text that a program wrote is left to the log reader.
   - A part that two others complain of, or that was changed, can be named though it writes nothing itself.
   - The part that was changed and then reported its own trouble before all others is preferred.
   - Warnings alone make no incident.
2. **0002, a few picked lines (R5).** `secant_court/said.py`.
   - Where one line in three of a short log reports trouble, one line stands for many, if another service is in trouble right after it. Such an answer is never sure.

## Checks (cases made by the gap fixer, not marks)

| | before | after |
|---|---|---|
| Written reports, words never used while building (seeds 7001 to 7015) | not run | 50 of 60 |
| Same, words opened once while building (last, seeds 901 to 912) | 0 of 48 | 48 of 48 |
| Healthy reports, seeds 7001 to 7015 | not run | 30 of 30 blame nobody |
| Short picked logs, new words (few2, seeds 4001 to 4020) | 16 of 60 | 59 of 60 |
| Quiet short logs, same run | 33 of 60 right | 60 of 60 right |
| Service logs, held-back (601 to 610) | 56 of 60 | 56 of 60 |
| 1,862 recorded systems in the repository | 1,732 | 1,732 |
| Amazon's recorded outages | 37 of 68, quiet blamed 7 of 52 | the same |
| Enemy cases as sent (34) | 6 right | 8 right |
| Enemy cases, readings one per row (22) | 4 right | 7 right |

The 50 of 60 was measured on the commit before a last correction for quiet notes; 40 of 48 on the final one (seeds 7001 to 7012).

## What is still wrong

- "88% of the CPU time goes to X" and like wordings of who uses something up: the service that suffers is named (7 of the misses).
- Enemy cases MD2 (clock service) and MD5 now get or keep a wrong name at LOW; GD1 and GD3 end without an answer.
- Enemy cases with a wide readings table need R1, which the builder has.

"Before" is round 10b with the outage patches (written reports) and with the outage, points and calm patches (short logs).
