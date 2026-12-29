# One patch: a real system always moves, so numbers alone need to stand out more than ever before

It goes on top of reports-on-round10 (2 patches). New `secant_court/calm.py`, two lines in `where.py`, switch `SECANT_CALM=on|off` in docs and .env.example, tests.
Whole suite with it: 1,153 pass, 1 skipped. No new package.

- Before a service is named from numbers alone, the same question is put to up to 12 earlier stretches of the same system. If nothing stands out more now than it did then, nobody is named.
- More failing requests, new errors in the log and a service that fell silent are never held back. With too little past, nothing changes.

## Checks (run by the gap fixer, not marks)

| Real or running systems | before | after | outages lost |
|---|---|---|---|
| TeaStore, quiet stretches blamed | 29 of 41 | 2 of 41 | 0 (33 of 41 right both) |
| Amazon's shop, quiet stretches blamed | 7 of 52 | 7 of 52 | 0 (37 of 68 right both) |
| Trainer's recordings, healthy blamed | 15 of 48 | 15 of 48 | 0 (131 of 192 right both) |

**What it costs:** of 1,862 made-up systems in the repository's own tests, 1,732 were right and 1,725 are now.
- It loses 9 of 1,434 outages that were right: 5 with long memory clean-ups, and one each with connection churn, rare slow requests, a cache rush and cut-off answers.
- They end as "not enough evidence", not as a wrong name. 2 busy or quiet days are gained.

**Caution:** I chose the thresholds while looking at TeaStore, so its 2 of 41 is no held-back figure. Amazon's quiet stretches don't improve. The examiner should mark it with the switch on and off.
