# The cloud session's fixes, measured on main at eca814e (27 December 2026)

- The cloud session made three changes for unfamiliar failure kinds on main at 3ac9ccf, each judged once on its own test (`cloud_seventh_test.md`, `cloud_eighth_test.md`, `cloud_ninth_test.md`).
- Main has moved since to eca814e, which brings its own signs for the same faults (a request that asks more than before, failures at several askers right after one service answered, requests that stand still).
- So each change was measured again here, on main as it is, against main with the change. Nothing was tuned on these runs.
- Every run: `third_test.py product --test <test> [--no-alert] --code <tree>`; all 30 results are in `cloud_tests_on_main/`.

## Which changes main still lacks
| Change | What it adds on top of eca814e |
|---|---|
| A service that alone asks others at least twice as often per request (`asks_more`) | nothing: not one answer changes on any of the ten runs; main's own sign for asking more covers it. Left out. |
| A service that alone asks a callee again after a good answer (`asks_again`) | 24 more right in all, none worse: all of them `cache_stampede`, which main alone names right in 1 of 70. Added. |
| Askers that fail right after one service answered them well (`_answered_then_failed`) | no answer changes, and no answer main calls sure changes; two wrong answers drop from confidence 0.55 to 0.45. Main now names the store itself where two askers fail. Kept apart, as Priya decides. |

## Right answers: main alone → main with `asks_again`
Known / brand-new / studied kinds right, of 56 / 28 / 28. Healthy systems named, of 28. "Sure and wrong" counts answers main itself calls sure (band HIGH).

| Test | Main alone | With `asks_again` | Healthy named | Sure and wrong |
|---|---|---|---|---|
| cloud seventh, with alert | 56 / 20 / 20 | 56 / **24** / 20 | 0 → 0 | 0 → 0 |
| cloud seventh, without | 55 / 17 / 19 | 55 / 17 / 19 | 0 → 0 | 0 → 0 |
| cloud eighth, with alert | 56 / 27 / 15 | 56 / 27 / **19** | 1 → 1 | 0 → 0 |
| cloud eighth, without | 55 / 25 / 13 | 55 / 25 / 13 | 0 → 0 | 0 → 0 |
| cloud ninth, with alert | 56 / 26 / 14 | 56 / 26 / **20** | 1 → 1 | 0 → 0 |
| cloud ninth, without | 56 / 19 / 13 | 56 / 19 / **14** | 0 → 0 | 0 → 0 |
| this machine's seventh, with alert | 54 / 20 / 24 | 54 / **24** / 24 | 3 → 3 | 0 → 0 |
| this machine's seventh, without | 52 / 16 / 19 | 52 / 16 / 19 | 0 → 0 | 0 → 0 |
| this machine's eighth, with alert | 56 / 25 / 19 | 56 / 25 / **24** | 2 → 2 | 0 → 0 |
| this machine's eighth, without | 52 / 22 / 15 | 52 / 22 / 15 | 0 → 0 | 0 → 0 |

- Every gain is a `cache_stampede` system named right (24 of them); no answer became wrong and no other answer changed.
- This machine's seventh and eighth tests were recorded after `asks_again` was written and never seen by it, so their 9 gains are the cleanest evidence. The cloud tests were opened for these changes before, so read their 15 gains as a check, not as new evidence.
- Without an alert, `cache_stampede` is still mostly missed (1 of 21 on the cloud tests, 0 of 14 on this machine's): the moment found without an alert is often too late for the second asking to stand out.

## Still a limit
- `connection_churn`: 1 of 28 right over the cloud eighth and ninth tests, with and without an alert, and 1 named wrong. No reading a bundle holds shows a new connection per call; a count of connections opened per second would be needed.
