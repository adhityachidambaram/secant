# Points: signs learned on real systems

- **Applies to:** round 7 (a7b515a), `git am *.patch`, 2 patches, my commit 88bb480. New files: `secant_court/points.py`, `points.json`, `tests/test_points.py`, `SECANT_RESEARCH/real_systems/`. It also changes `where.py` (three small places, yours), `.env.example`, `docs/setup.md`.
- **What it fixes:** the order of the services on real systems. A replaced service whose memory and load fall together, a usual callee that goes missing below a failing caller, a database that only its container shows.
- **What it can't do:** it never decides whether anybody is named, and a service it puts first is never sure. `SECANT_POINTS=off` gives round 7 exactly (checked).
- **WARNING:** no unseen test has seen this version. The sealed test was opened with the version before the repair (69 to 90 of 356, but it lost 73 older cases). Please judge it on fresh cases before it goes in.

| Check | Round 7 | With the points |
|---|--:|--:|
| Three real systems, opened already (356) | 69 | 97 |
| Five real systems, each left out of the learning (474) | 167 (round 6) | 226 |
| Older cases, outages (1,918) | 1,665 | 1,661 |
| Older cases, healthy (434) | 426 | 426 |
| Messy cases (1,269) | 1,136 | 1,138 |
| ... with missing data (173) | 123 | 114 (one outage in nine forms) |
| My 240 recordings, outages (192) | 128 | 135 |

- **Tests run:** all 830 of Secant's tests pass (817 and 13 new). The kit part of `guard_all.py` passes. Its part for the older cases says no, for 679 against 684 among the other kinds, because it allows no loss at all.
- **Still to come:** when to name nobody (register, network-trainer.md).
