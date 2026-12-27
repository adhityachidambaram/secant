# Running log of traps

One line per trap: what fools Secant, why, what was done, the numbers before and after, and where it stands.
Status: **open** (not fixed), **closed** (fixed and the fix held on fresh cases), **limit** (the data cannot show it), **dropped** (a fix was tried and taken out).

| # | Trap | Why Secant falls for it | Solution tried | Before → after | Status |
|---|---|---|---|---|---|
| 1 | Late alert | It compares with the half hour before the alert's start; a late start puts the fault inside "before" | Look back in the readings for an earlier start of the same change (round 1) | fresh: 6 of 6 without it, 6 of 6 with it; it only helped one unrelated case | dropped (no gain on its own trap) |
| 2 | Busy, healthy day | The service that moved most is named even when every service moved together | Name no one when load rises evenly everywhere with nothing failing or slowing (round 1) | fresh healthy systems: 12 of 14 → 14 of 14; older tests unchanged | closed |
| 3 | Dead or hanging database | Failures start at the asker, whose calls time out; the database's own silence was not weighed | Prefer the callee that stood still or went quiet (round 1) | fresh: +1 case; older tests: 977 → 974 right (it blamed the quiet callee of a buggy service) | dropped (made known faults worse) |
| 4 | Pod names in metrics | Metrics labelled with pod names are a different service from the traces' | Read pod names as their service (round 1) | fresh unfamiliar names: 5 of 6 → 6 of 6; older tests unchanged | closed for the kit's names; Kubernetes names without traces fixed in round 2 (+2 per deploy version) |
| 5 | Two causes at once | Only one cause is ever reported | List a second cause with its own new evidence (round 1) | fresh: 0 of 12 complete → 5 of 12; older tests unchanged | partly closed. Examiner: the second name is wrong in 29 of 130 one-cause outages; my outages show only 2 of 86. A guard needing a sign of its own lost 2 real second causes and was taken out (round 2) | 
| 6 | Logs only | A bundle without requests or readings was not read as a service incident | Read service log lines and an alert as a service incident (round 1) | fresh: no gain | dropped (no gain) |
| 7 | Slow network link | Only the asker sees the delay; no reading of the link exists in the bundle | none | kit 1: 0 of 3 | limit |
| 8 | Rare failures (1 in 30) | Too few failures to stand out | none yet | kit 1: 2 of 3 | open |
| 9 | Metrics stop when the fault starts | A fault only metrics show cannot be seen | none | kit 1: 2 of 3 | limit |
| 10 | Connection churn | No reading in a bundle shows a new connection per call | none | 1 of 28 | limit |
| 11 | Wrong key, logs only | The refusing service writes the errors; the asker with the wrong key is the cause | none yet | kit 1: 0 of 1 | open |
| 12 | A list of deploys beside the outage | Any change, run or snapshot in the bundle turned off the search for the faulty service, so a harmless deploy was blamed | Round 2: find the service from the evidence first; name a change only if it touched that service in the 30 minutes before its trouble | fresh, harmless deploys: 16 of 112 → 97; deploy on the faulty service: 8 of 99 → 82 (change named in 79 of 85 where the service was found); old harmless deploy on it: 3 of 99 → 84, never named | closed |
| 13 | A raw RCAEval case folder | A wide metrics table (one column per service and reading) is read as a data table, and log lines are owned by the host, not the container | none yet | one case read: named the front-end, slowly | open |
| 14 | An edit made after the run that wrote the number | The time test compared a change with the alert, not with the run; undoing the late edit restores the total, so the replay agrees | Round 2: a change to a job counts only if the job ran after it, before the alert | fresh (50 warehouse cases): late edit named 17 → 0, right 33 → 46 | closed |
| 15 | A step that cannot be run again on the copy | Its stored table stays, so undoing the guilty change "changes nothing" and clears it; a query that gives nothing counted as "the same total" | Round 2: such a replay is void, never a clearing | fresh (95 warehouse cases, two seeds): guilty change cleared 16 → 0, right 58 → 61 | partly closed: a harmless edit is named at LOW in 29 of 95 |
| 16 | A second name that only suffers | A service that fails because of the first is listed as a second cause | Needed a sign of its own (trouble in requests that never reach the first); lost 2 real second causes on fresh cases | — | open: my outages lack the examiner's shape (shared victims, an overloaded store) |
| 17 | Shared words as evidence (outside claims 4, 7, 8) | Two shared words place a change on the path, act as its mechanism and cancel a measured "healthy data" veto | none yet | examiner: sure and wrong 3 of 3 each | open, round 3 |
| 18 | Edits that hide each other (claim 6) | Restoring a whole table, or undoing with later edits, stops the search for the pair | none yet | examiner: a guilty edit cleared in 15 of 15 | open, round 3 |
| 19 | Log lines that are not real writes (claim 3) | A refused, rolled back or old write counts | none yet | examiner: wrong first lead 9 of 9 at LOW | open, round 3 |
| 20 | Wrong map or clock (claim 1) | Either record ends the examination of a change | none yet | examiner: guilty change cleared 6 of 6 | open, round 3 |
| 21 | "All is well" when nothing was compared | A missing column falls back to another; split means are summed; the tolerance grows | none yet | examiner: false comfort 4 of 4 | open, round 3 |
| 22 | The ledger never doubted; thin history too sure | A ledger that is itself unfinished is taken as truth; fewer healthy days do not lower the ceiling | none yet | examiner: 3.6 and 2.0 marks | open, round 3 |
