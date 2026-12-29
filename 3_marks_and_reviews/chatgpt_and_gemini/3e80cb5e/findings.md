# Round 10 (3e80cb5e, meant for main): checked by running, 29 Dec 2026, 06:38 to 06:55 IST

All cases made up by this desk; nothing from the examiner's exam. Scripts: repro/ (r10n.py REPO, r10.py REPO).

## Serious
- **X1 (ChatGPT's R2), HIGH, NEW in round 10, confirmed by running.** parts.py `_volume_explains` (switch VOLUME): a day whose rows were loaded two or three times is closed as FALSE_ALARM at HIGH when the ledger is fed from the same rows.
  - 24 of 24 days (rows repeated once or twice, under new order ids, or with the SAME order ids and only a new load number; 6 seeds each). Public main: 0 of 24, it says "not settled". Round 12 has it too.
  - With VOLUME = False: 0 of 24.
  - Why: it counts rows with COUNT(*), though its note says "each of its own". `_held_twice` runs first but misses copies that differ in one column (a load number, a new id).
  - At one and a half times the rows, all versions close it as fine (older).
  - Way out: switch VOLUME off, or let it excuse a day only when today's rows, without id and load columns, repeat each other no more than on other days.
  - Cost of switching off: some honest busy days get "not settled" again (builder's figure for all healthy-day work together: 96 of 96, main 15; not split by switch).
- **X2, HIGH, older (main too), found by this desk.** An alert.json in Secant's own form (day, node, fired_at) without `kind` or `id` stops the whole investigation: KeyError 'kind', verdict NOT_RUN. And with such an alert.json, CSV files beside it are ignored without a word.
- **X3, HIGH, older (main too), found by this desk.** The headline can say "No active incident; transient signal self-recovered" while the verdict is INSUFFICIENT_EVIDENCE. Seen in 6 of 10 folders of CSV files where the alert's number equals the ledger's, five of them real faults (rows loaded twice, two ledger rows, ChatGPT's killer case). agent/graph.py merge_observation keeps the first guess of agent/observe.py `_is_false_alarm`. Nothing recovered: the words are made up.
- **V1, HIGH, older.** Two faults that hide each other with only amounts moved and 3 earlier days: still FALSE_ALARM at HIGH (ChatGPT's killer case). With 9 earlier days it is caught.

## Smaller
- **X4 (ChatGPT's strict mark), MEDIUM, older.** "Recovered by itself" at HIGH when any job ran after the alert, even an unrelated one (newsletter), and also with a failed step that day. The number does match the ledger by then. Without such a job round 10 now says LIKELY_CAUSE at LOW, main closed it.
- **X5 (ChatGPT's R1), MEDIUM, older.** Two different ledger numbers for one day with nothing to tell them apart: the last one is taken and nothing says so.
- An orders table given as orders.csv with a day column is read as measurements, not as a table, so an honest day can't be called healthy from CSV files alone.

## Fixed since round 9
- W1: the busy unrelated container is blamed in 1 of 18 (round 9: 18 of 18), no crash.
- Wrong number in the alert: still never closed as fine in the CSV checks.

## The reviewers' audit points: 7
- ChatGPT: 2 of 2 true (R2 high and new, R1 older).
- Gemini: 0 of 5 hold as faults. C1 and A1 (division by zero) wrong: zero days are filtered out one line earlier. NFS1 is older code that this diff doesn't touch, and by design. G1 (fixed tolerance of half a cent) true only for numbers under a cent, LOW. RR1 speculation, not measured.

## Marks (one question each, single answers swing by 5 to 11 points)
| | ChatGPT | Gemini |
|---|---|---|
| Usual question | 61 | 85 |
| Strict, hostile judge | 52 | 51 |
- Round 9's usual marks: ChatGPT 56 and 61, Gemini 81 and 70. No clear change.
- This time the question also showed the enemy cases' weak results.
- Mistakes in the strict marks: ChatGPT took 2 points for "5 of 5 healthy ones blamed"; the text says 3 of 5. Gemini's own deductions under heading 4 add up to 10, not 7, so its total should be 48.

## Enemy cases (53), 34 open and 19 held back
| | Round 10 | Round 12 |
|---|---|---|
| Right cause | 8 (6 + 2) | 10 (8 + 2) |
| Cause only quoted in the text | 5 (3 + 2) | 4 (2 + 2) |
| Right place only | 4 (3 + 1) | 3 (2 + 1) |
| Wrong cause | 10 (6 + 4) | 2 (2 + 0) |
| Not enough evidence, though provable | 13 (6 + 7) | 23 (12 + 11) |
| Refused | 8 (5 + 3) | 6 (3 + 3) |
| Healthy day blamed | 3 | 1 |
| Healthy day left open | 2 | 4 |
| Crash, or closed as fine by mistake | 0 | 0 |
- 90 file forms: 40 refused by both, no crash.

## Not checked
- The search over many edits, replays on a changed copy, dates and file limits were not sent and not tested here.
- The marks were asked once each to spare the plan's limit.
