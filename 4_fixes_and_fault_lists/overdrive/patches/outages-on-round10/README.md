# Outages given as service logs (4 patches, on round 10b, 6b0041e0)

- **Apply:** `git am 000*.patch` on 6b0041e0. Nothing in frontend/ or web/. Not marked by the examiner. Not pushed.
- **Found:** a folder with service log lines (and readings in a time, service, metric, value table) but no requests was read as failed nightly jobs, so a caller was named as a job.

| Patch | What it does |
|---|---|
| 1 | Such a folder is a service incident, in ten forms of log. Nightly jobs stay jobs |
| 2 | A warning never written before counts as trouble. An error that only says "something behind me failed" counts a quarter |
| 3 | New file `secant_court/taker.py`: the one that uses up connections, locks, space or calls is named, not the part that runs short |
| 4 | Tests |

| Held-back wordings, seeds 601 to 610 | Round 10b | With the patches |
|---|--:|--:|
| Somebody takes what others share (three kinds) | 0 of 30 | 26 of 30 |
| The part below speaks first (two kinds) | 2 of 20 | 20 of 20 |
| Two outages at once, both named | 0 of 10 | 10 of 10 |
| Healthy, a busy client named in the lines | 10 of 10 | 10 of 10 |

- **Recorded systems in the repository (1,862 in 3 formats):** 1,738 right before and after. One outage more is found, one healthy system is now named at LOW.
- **Real-style recordings with requests (30):** the same answers in number, 18 of 21 outages and 3 of 9 healthy, before and after.
- **Round 10b's low figures** come from the misread folder. Outages with requests or wide tables of readings were read rightly before.
- **Caution:** I wrote both the opened and the held-back wordings, so other people's words may do worse.
- **Tests:** the whole suite with the 4 patches: 1,110 pass, 1 skipped. Style check passes.
