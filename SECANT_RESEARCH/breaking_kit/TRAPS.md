# Running log of traps

One line per trap: what fools Secant, why, what was done, the numbers before and after, and where it stands.
Status: **open** (not fixed), **closed** (fixed and the fix held on fresh cases), **limit** (the data cannot show it), **dropped** (a fix was tried and taken out).

| # | Trap | Why Secant falls for it | Solution tried | Before → after | Status |
|---|---|---|---|---|---|
| 1 | Late alert | It compares with the half hour before the alert's start; a late start puts the fault inside "before" | Look back in the readings for an earlier start of the same change (round 1) | fresh: 6 of 6 without it, 6 of 6 with it; it only helped one unrelated case | dropped (no gain on its own trap) |
| 2 | Busy, healthy day | The service that moved most is named even when every service moved together | Name no one when load rises evenly everywhere with nothing failing or slowing (round 1) | fresh healthy systems: 12 of 14 → 14 of 14; older tests unchanged | closed |
| 3 | Dead or hanging database | Failures start at the asker, whose calls time out; the database's own silence was not weighed | Prefer the callee that stood still or went quiet (round 1) | fresh: +1 case; older tests: 977 → 974 right (it blamed the quiet callee of a buggy service) | dropped (made known faults worse) |
| 4 | Pod names in metrics | Metrics labelled with pod names are a different service from the traces' | Read pod names as their service (round 1) | fresh unfamiliar names: 5 of 6 → 6 of 6; older tests unchanged | closed |
| 5 | Two causes at once | Only one cause is ever reported | List a second cause with its own new evidence (round 1) | fresh: 0 of 12 complete → 5 of 12; older tests unchanged | partly closed (7 of 12 still name one cause) |
| 6 | Logs only | A bundle without requests or readings was not read as a service incident | Read service log lines and an alert as a service incident (round 1) | fresh: no gain | dropped (no gain) |
| 7 | Slow network link | Only the asker sees the delay; no reading of the link exists in the bundle | none | kit 1: 0 of 3 | limit |
| 8 | Rare failures (1 in 30) | Too few failures to stand out | none yet | kit 1: 2 of 3 | open |
| 9 | Metrics stop when the fault starts | A fault only metrics show cannot be seen | none | kit 1: 2 of 3 | limit |
| 10 | Connection churn | No reading in a bundle shows a new connection per call | none | 1 of 28 | limit |
| 11 | Wrong key, logs only | The refusing service writes the errors; the asker with the wrong key is the cause | none yet | kit 1: 0 of 1 | open |
| 12 | A list of deploys beside the outage | Any change, run or snapshot in the bundle turned off the search for the faulty service, so a harmless deploy was blamed (examiner report 1: right service 37 of 39 → 0 of 39 with three harmless deploys) | Round 2: find the service from the evidence first, then list only a change made to that service shortly before | reproduced: a retry storm at partner became "job media" | open (round 2) |
| 13 | A raw RCAEval case folder | A wide metrics table (one column per service and reading) is read as a data table, and log lines are owned by the host, not the container | none yet | one case read: named the front-end, slowly | open |
