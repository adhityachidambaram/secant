# One patch: an outage told in service logs and a list of changes, with no readings

It goes on top of all ten earlier patches (outages, points, reports, calm). It applies on round 12 (2c9125c7) without conflict. No new package. Whole suite on the ten patches plus this one: 1,169 pass, 1 skipped.

**The cause of the loss:** the time of the alert was taken for the start of the trouble. An alert fires minutes after the first error, so the errors before it counted as "always been like that", and nobody was named.

- Without readings or requests, the trouble begins with the first new error in the half hour before the alert.
- Trouble at a service right after a change to it, or right after a change to the service it complains of, counts from the first line. From a short log, such an answer is never sure.
- Where all errors speak of trouble behind them, the only part that was changed shortly before is the lead.
- "2026-11-14T13:31:07Z ERROR search-svc connection refused" is read with its service (new `ingest/anything/writers.py`).
- A quiet log blames nobody. An error of one bad request is no outage. A note without any trouble is refused, as in round 10.

## Round 12 with this patch against round 10b, case by case (new seeds, my own cases, not marks)

| | round 10b | with the patch | round 10b right, now lost |
|---|---|---|---|
| Sick, as separate files | 43 of 264 | 226 of 264 | 0 |
| Healthy, as separate files | 66 of 132 | 132 of 132 | 0 |
| Sick, as one note | 0 of 264 | 162 of 264 | 0 |
| Healthy, as one note | 132 of 132 | 132 of 132 | 0 |

Half of these use words and service names that I never opened while building. One answer in 792 is wrong and sure.

## Recorded outages, against round 10b (measured before the last two small edits, which touch only cases without readings)

| | round 10b | now | lost | gained |
|---|---|---|---|---|
| Amazon's shop (68 outages, 52 quiet) | 25 right, 7 blamed | 37 right, 7 blamed | 1 | 13 |
| TeaStore (41 outages, 41 quiet) | 32 right, 29 blamed | 33 right, 2 blamed | 0 | 28 |
| Trainer's recordings (192 outages, 48 healthy) | 125 right, 15 blamed | 131 right, 15 blamed | 4 | 10 |

The five lost ones come from the learned signs (SECANT_POINTS), not from this patch. Made-up systems in the repository: 1,738 of 1,862 with round 10b, 1,725 now.

## Still wrong

- One note in which only one service writes: often no answer.
- Words for failure that the list doesn't know, such as "undefined is not a function".
- "88% of the CPU time goes to X" in a note names the service that suffers.
