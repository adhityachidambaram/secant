# Running log of traps

One line per trap: what fools Secant, why, what was done, the numbers before and after, and where it stands.
Status: **open** (not fixed), **closed** (fixed and the fix held on fresh cases), **limit** (the data cannot show it), **dropped** (a fix was tried and taken out).

| # | Trap | Why Secant falls for it | Solution tried | Before → after | Status |
|---|---|---|---|---|---|
| 1 | Late alert | It compares with the half hour before the alert's start; a late start puts the fault inside "before" | Look back in the readings for an earlier start of the same change (round 1) | kit 1: 4 of 6 → judged in round 1 | testing |
| 2 | Busy, healthy day | The service that moved most is named even when every service moved together | Name no one when load rises evenly everywhere with nothing failing or slowing (round 1) | kit 1: 8 of 11 → judged in round 1 | testing |
| 3 | Dead or hanging database | Failures start at the asker, whose calls time out; the database's own silence was not weighed | Prefer the callee that stood still or went quiet (round 1) | kit 1: 2 of 3 → judged in round 1 | testing |
| 4 | Pod names in metrics | Metrics labelled with pod names are a different service from the traces' | Read pod names as their service (round 1) | kit 1: 5 of 6 → judged in round 1 | testing |
| 5 | Two causes at once | Only one cause is ever reported | List a second cause with its own new evidence (round 1) | kit 1: 0 of 6 complete → judged in round 1 | testing |
| 6 | Logs only | A bundle without requests or readings was not read as a service incident | Read service log lines and an alert as a service incident (round 1) | kit 1: 1 of 3 → judged in round 1 | testing |
| 7 | Slow network link | Only the asker sees the delay; no reading of the link exists in the bundle | none | kit 1: 0 of 3 | limit |
| 8 | Rare failures (1 in 30) | Too few failures to stand out | none yet | kit 1: 2 of 3 | open |
| 9 | Metrics stop when the fault starts | A fault only metrics show cannot be seen | none | kit 1: 2 of 3 | limit |
| 10 | Connection churn | No reading in a bundle shows a new connection per call | none | 1 of 28 | limit |
| 11 | Wrong key, logs only | The refusing service writes the errors; the asker with the wrong key is the cause | none yet | kit 1: 0 of 1 | open |
