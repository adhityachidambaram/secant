# Found by the review desk (ChatGPT's and Gemini's points, each checked on round 7, a7b515a)

Full text, numbers and scripts: secant-reviews/a7b515a/design-exam/findings.md and repro/. "Rule" = shown on the engine's own functions with made-up totals; "whole run" = complete investigations.
- HIGH | repair.py `Worlds.loud`, `_moves` | two faults that only act together (each alone moves under 1%) are both cleared; an innocent change of the gap's size is convicted instead | `python x_masks.py <repo>` (rule) | gap fixer (gaps 2, 3)
- HIGH | repair.py `_choices`, PRIOR | more than three faults: none found, or three named as "restored"; an innocent change as big as the gap convicted at 0.99 | `python x_worlds.py <repo>` (rule) | gap fixer (gap 3)
- HIGH | repair.py `_replayed_in_full` | a pair whose effects don't add up is lost beside 6 to 10 innocent changes, since only the best sums of single effects are replayed | `python x_worlds.py <repo>` (rule) | gap fixer (gaps 2, 3)
- MEDIUM | repair.py `_weigh` | the true cause isn't listed: innocent changes convicted by chance in 1 to 21% (rule, x_chance.py); in 192 whole runs only ever at LOW (x_unlisted.py) | gap fixer; examiner may want to test it
- MEDIUM | telemetry.py `_move` | a measure that was always 0 gets an endless ratio and leads; 1 of 12 whole runs on readings alone changed | `python x_part_b.py <repo>` | builder
- MEDIUM | telemetry.py `order_by_rule`, `_at_fault` | ratios of different measures compared; a caller whose CPU doubled is blamed for a service 4 times slower | `python x_part_b.py <repo>` (rule) | builder, network trainer
- MEDIUM | sqlguard.py | USING SAMPLE and TABLESAMPLE count as repeatable; 4 runs gave 4 sums | `python x_part_b.py <repo>` | gap fixer (gap 1)
- MEDIUM | mechanism.py `fit` | raising and lowering a memory limit fit "memory limit exceeded" alike | `python x_part_b.py <repo>` | builder
- MEDIUM | repair.py `_choices` | 100 suspects 6 s, 150 27 s and 240 MB, outside the budget | `python x_speed.py <repo>` | gap fixer; auditor for the speed report
- MEDIUM | ingest assemble.py `_readings_shaped` | a readings table with a column named job..., batch... or exit... isn't read as readings | secant-reviews/a7b515a/repro/w_claims.py and findings.md G1 | builder says fixed in round 8; to be checked
- LOW | where.py `_the_change` | a change after the estimated start is dropped when any earlier warning exists, also an unrelated one | secant-reviews/a7b515a/repro/w_claims.py, R1 | builder
- LOW | attribute's split, silence of all readings, negative levels, a column called session_user, short waits put first | design-exam/findings.md D10 to D14 | builder, gap fixer

# Added 29 Dec, 00:46 IST: round 9 (11ffdfb3). Full text: secant-reviews/11ffdfb3/findings.md, scripts in its repro/
- HIGH, NEW | telemetry.py `held_back_first` | an unrelated container that gets 3 times busier near the start is put first: a right answer becomes a wrong one at LOW in 18 of 18 (16 or 17 of 18 right with HELD_BACK off); 2 memory leak outages crash with a division by zero in next_step.py `_between_services` | `python y_f2.py`, `python y_f2d.py` | builder, before a merge
- HIGH | parts.py | two faults that hide each other, amounts only, no row lost, 3 earlier days: closed as fine at HIGH, 8 of 8 | `python make_amounts.py` | builder or gap fixer
- MEDIUM to HIGH | redaction_patterns.yaml `basic_auth_header` | a login whose coded text has no digit stays readable, 620 of 2,000 | `python y_f1.py` | builder
- MEDIUM | redaction_patterns.yaml | 22 of 52 secret shapes not masked (a few are doubtful cases) | `python z_sec.py` | builder
- Checked as fixed: auditor's A1 and B1, U1 as reported, U2, G1, R1. Still open: D1, D5 to D8, B3.

# Added 29 Dec, 06:55 IST: round 10 (3e80cb5e). Full text: secant-reviews/3e80cb5e/findings.md, scripts in its repro/
- HIGH, NEW | parts.py `_volume_explains` (VOLUME) | a day whose rows were loaded twice or three times is closed as fine at HIGH when the ledger is fed from the same rows: 24 of 24; main and VOLUME=False 0 of 24 | `python r10n.py <repo>` | builder, before any push
- HIGH | tools/evidence_folder.py, agent | alert.json with day, node and fired_at but no kind or id: KeyError, NOT_RUN; CSV files beside such an alert are ignored without a word | r10.py | builder
- HIGH | agent/graph.py `merge_observation` | headline "No active incident; transient signal self-recovered" while the verdict is not enough evidence | `python r10.py <repo>` | builder
- MEDIUM | observe.py `false_alarm` | "Recovered by itself" at HIGH when an unrelated job ran after the alert | r10n.py, S1 | builder
- MEDIUM | ingest references.py `_one_a_day` | two different ledger numbers for one day: the last is taken without a word | r10.py, R1 | builder
- Checked as fixed: W1 (1 of 18). Still open: V1.

# Added 29 Dec, 07:18 IST: round 10c (d664c129). Full text: secant-reviews/d664c129/findings.md
- X1 fixed for exact copies (0 of 24). MEDIUM, X6 | parts.py `_volume_explains` | a day loaded twice with every amount changed is still called fine, 8 of 8 | `python x1.py <repo> 1` | builder, later
- X3 half fixed: "The alert recovered by itself" and the flag stay | agent/graph.py | builder, later. X2 open.
