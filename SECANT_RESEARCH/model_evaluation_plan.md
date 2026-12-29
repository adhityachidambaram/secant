# How Secant is tested here

Written on 26 December 2026, before the testbed, its variations and the fresh data-path incidents were scored. The service-fault test on RCAEval had already run once.

## What is frozen

The engine is used as it stands (mark in every result file). Nothing in `secant_court/`, `config/`, `playbooks/` or `guardrails/` was changed for or after a score in this folder. If it is changed later, these cases count as seen and a new blind set is needed.

## The tests

| Test | Cases | Evidence level | What is asked |
|---|---|---|---|
| Service faults, outside data | 270 cases of RCAEval (RE2-OB, RE2-TT, RE3) | 4 | Which service holds the fault? |
| Service faults, own test system | Recorded runs of real mechanisms | 5 | Is something wrong? Where? Since when? |
| Variations of those runs | Changed copies and sums | 6 | Where does it break? |
| Data path | Fresh incidents of `bench.suite`, new seed | 5 for retold outages, 6 for the rest | Which change or job is the cause? Which band? Any innocent change blamed? |

The 268 historical records carry no raw telemetry, because none is published. They are used for the taxonomy, for choosing mechanisms and as a protected list. **They are not scored, and no number here is a score on historical incidents.**

## Three tracks

1. **Known families**: cpu, memory, slow service, late or lost answers. The ranking rule was developed on faults like these.
2. **New combinations**: two faults at once, a refusal made worse by retries, sums of two runs.
3. **Unseen mechanisms**: locks, pools, expired credentials, refused keys, dropped columns, full key ranges, poison messages, emptied caches, rate limits, stopped services, traffic surges.

## Splits

- All variations of one run stay with that run, and all runs of one mechanism stay in one part.
- RCAEval is split by system. It is kept for testing only.
- At first Secant had nothing to train on these cases; the order of services was trained later, see the note at the end. The parts are there for whoever changes it: `train` and `validation` may be looked at, `test` may not.

## Measures

| Asked for | Measured by | Where |
|---|---|---|
| A. Detection | precision, recall, F1, area under precision-recall, false alarms on healthy windows, delay in seconds | testbed, variations, RCAEval |
| B. Classification | macro F1 over the failure classes | data path, the group with one incident family per class; not offered for telemetry |
| C. Localisation | Top-1, Top-3, Top-5, against BARO and against chance | testbed, variations, RCAEval |
| D. Causal chain | not measured: no outside data set states the chain in a form that can be compared | |
| E. Dependency tracing | share of data-path incidents where the changed node is found | data path |
| F. Evidence | share of claims whose evidence number exists and is not marked unverified | data path |
| G. Confidence | Brier score, calibration error, share right per band | data path |
| H. Repair advice | not measured: Secant gives none at Level 1 | |
| Effort | seconds per case, replays | data path |

Where there is no answer to find (the faulty service sends no readings, or nothing is wrong), naming nobody with confidence is right.

## Rules for reading the results

- Levels 4, 5 and 6 are never added together.
- Every share is given with its number of cases and, where useful, a 95% interval that treats runs of one mechanism as one group.
- A result that is worse than the baseline is reported next to the ones that are better.

## Added on 26 December 2026: training the order of services

Written after the scores of the unchanged engine and before the test part was opened for the trained one.

- **What is learned:** the worth of 16 signs in a service's readings, for example "it fails without waiting". The weights are in `secant_court/signs.json`.
- **Where it is used:** only where some service reports failures. Everywhere else the earlier rule decides, as before.
- **Learned from:** 614 cases. 465 are from RCAEval RE1 and RE2-SS, 18 are recordings of the test shop and 131 are variations of them.
- **Chosen with:** 74 cases of the part `validation`, and every failure type and outside system left out in turn. Five versions were compared: all signs or only clear rises, each learned from all cases or only from those with failures, and the one kept.
- **Choice:** left out in turn 78.3% first, against 71.2% for the rule. Validation 66.2% against 63.5%.
- **What limits it:** almost none of the outside cases reports failures (1 of 465). So what is learned about failures comes from the test shop alone.
- **Test, once:** the recordings and variations of the part `test`, and RCAEval RE2-OB, RE2-TT and RE3. These 270 outside cases were scored with the earlier rule before, so they are a second look. The scores of the rule and of BARO on the test part of the shop were seen too, those of the trained order were not.
- The learned order stays only if it is not worse than the rule on the test part, whatever single group gains or loses.

### What happened

- **The test part was scored twice.** After the first time a unit test, not a score, showed that a service without any measured waiting time was said to "fail without waiting". The sign was corrected and the weights learned again. Weights and scores came out the same.
- The learned order was not worse than the rule on the test part, so it stayed. The numbers are in [reports/findings.md](reports/findings.md).
- The published benchmark was measured again with the new engine, `1a4c2344c8ecba90`. No answer changed.
- Later the same day IncidentDB, MSDS, the logs of RCAEval RE2 and RE3, and the traces of RE3 were fetched. Nothing was trained or scored on them.

## Second training: written on 26 December 2026, before any score of it was seen

**Question.** Does Secant name the faulty service more often when it also reads silence and error lines, and does it say "not sure" when it should?

**New recordings.** `reconstructed_incidents/testbed/many.py` draws a new small system for every run: names, number of services, connections, wording of errors, and whether a service passes an error on. No two runs share a system.

| Part | Seeds | Kinds of fault | Used for |
|---|---|---|---|
| learning | 1 to 396 | 12 | weights and every choice; systems and kinds are left out in turn |
| learning, outside data | RCAEval RE1, RE2 and RE3, all looked at before | cpu, memory, disk, socket, delay, loss, code faults | weights and choices; every system is left out in turn |
| final test | 1000 to 1151 | all 19, of which 7 appear nowhere in learning | opened once, after every choice is fixed |

**Recorded again.** The first learning recordings (1 to 240) were thrown away before anything was kept from them: the stores of the drawn systems wrote to disk so slowly that they failed before a fault was put in. No test recording existed yet.

The seven kept kinds: expired, crashes, wrong_address, impatient, number_limit, slots_held, bad_release.

**Fixed before the test is opened.** The signs, the weights, the limit for "not sure" and the code. The limit is chosen on learning runs scored by weights that never saw them.

**Reported whatever comes out.** Share with the faulty service first and among the first three, with 95% ranges; the same for the engine before this training and for BARO; kept kinds separately from known kinds; how often a named service is right and how often Secant says "not sure"; false alarms where nothing was wrong.

**Not counted as proof.** RCAEval and the first test shop have been looked at before, and one repetition of the RE3 logs was read while planning. They now belong to learning. Their scores are given with the system left out, marked as seen before, and never as an unseen test.

**Second unseen test.** OpenStack-RCA-Bench, logs only, scored once after everything is fixed. INC-2026-059 is opened to learn the file format and is left out of the score.

**99.9%.** A share that high can only be shown with thousands of unseen cases without a miss (3,000 for a 95% lower limit of 99.9%). With 152 cases and no miss at all, the lower limit would be 97.5%. No result here will be called 99.9%.

### Fixed on 26 December 2026, before the test was opened

- **Learned from:** 396 drawn systems, the test shop and its variations, and 735 cases of RCAEval. `secant_court/signs.json` has the SHA-256 `9f913cd69c5d063c9928a287bc7c5d7cdf968e209b065475c7be70bc85705114`.
- **Signs:** 44. New ones are what recorded requests show, and a short jump in processor time.
- **Where learning starts:** seven signs start with a weight that follows from their meaning, such as "silent" or "asks and is refused". The failures then move it. This way a sign keeps its worth for a kind of fault that is not among the learned ones. More than twenty combinations of start and strength were compared on left-out systems and kinds, so the left-out shares are a little too good. The test is there for that.
- **When a service is named alone:** at least 94% of the belief, a plain sign at the service itself, and no refusal, because a refusal looks the same from both sides. The limit is the lowest one from which 95% are right on average over four families of left-out cases: known kinds, new kinds, the shop, and public recordings. Among the public ones 37 of 44 were right.
- **Healthy swings:** a rise counts when it goes twice as far as the service went by itself in healthy times.
- **When log lines may speak:** not against a clear rise in the readings.

### Two more sources, split on 26 December 2026 before their test parts were read

The 152 systems from seed 1000 on are still closed. The order fixed above is replaced once more before they are opened, because these two sources teach what the others lack: a service that is stopped, killed or started again.

| Source | Learned from | Kept for the test | How it was split |
|---|---|---|---|
| OpenStack-RCA-Bench, 64 failures | 29 | 35 | by the parity of the SHA-256 of the incident's name |
| MSDS, 31 restarts of containers | the first 15 in time | the last 16 | by time |

- **MSDS:** the restarts and their times come from the reports of the experiment, not from the labels of AERCA. An answer is right when it names a program of the restarted container (`glance`, `neutron` or `nova`).
- **OpenStack-RCA-Bench:** an answer is right when it names the service or its container. Lines with the injector's own commands are dropped, because they contain the answer. The names HAProxy uses for a service count as that service.
- **Read before the split:** the kinds of failure in the whole bench, and the names of the programs in the whole MSDS log. No line of a test part.
- **No readings:** both sources have log lines only here, so they say nothing about readings or requests.

### Fixed again on 26 December 2026, 23:40, before any test part was opened

This replaces the order fixed above. Neither the 152 systems nor the test parts of the two new sources had been read.

- **Learned from:** what is listed above, and the learning parts of OpenStack-RCA-Bench (29) and MSDS (15). `secant_court/signs.json` has the SHA-256 `b9060fea568152d6a7d3c8941f4fb1fbd0093f1e5f713f1c9a7a2e1c86a56898`.
- **Signs:** 48. The four new ones say that a service went down, came up again, or was the first to do either (`secant_court/stops.py`).
- **Only the first 90 seconds count.** In the learning cases, restarts of the faulty service came within 73 seconds, and restarts that a fault led to almost always after 170. The limit was chosen on RCAEval RE2 and RE3.
- **A written stop or start always speaks,** also against a clear rise in the readings. A short jump in processor time stands for a start only when nobody wrote about one.
- **Strength 0.002.** About sixty combinations were compared by now, so the left-out shares are a little too good.
- **When a service is named alone:** 98% have to be right on average over the four families, and 95% in each. That gives the same limit as before, 94% of the belief.
- **What RCAEval RE3 can and can't show:** its faults were put in by starting a service again with faulty code, so a restart line gives the place away. A bad release does the same in real life. A code fault that sleeps for days and then wakes up isn't covered.

## The first test, opened once on 26 December 2026, 23:44

All rows are in [trained_ranker_first_test.json](reports/trained_ranker_first_test.json). The order was the one fixed at 23:40.

| Kept for the test | Failures | Faulty service first | Among the first three | Named with certainty, and right |
|---|--:|--:|--:|--:|
| Drawn systems, all evidence | 136 | 118 (86.8%, 95% interval 80.0 to 91.5) | 135 | 97 of 104 |
| of them kinds learned from | 80 | 77 | 80 | 61 of 62 |
| of them kinds never learned from | 56 | 41 | 55 | 36 of 42 |
| Drawn systems, log lines and readings only | 136 | 105 | 130 | 47 of 47 |
| Drawn systems, readings only | 136 | 81 | 121 | 7 of 8 |
| OpenStack-RCA-Bench | 35 | 31 | 32 | 29 of 31 |
| MSDS | 16 | 16 | 16 | 13 of 13 |

In the 16 healthy systems nobody was named with certainty.

**What it taught.** Most misses were of one kind: a service refuses or is no longer reached, and it is unclear whether the fault lies with it or with the one that asks.

## The second test, written on 27 December 2026 before it was recorded

The first test is open, so it can't show anything new any more. The 152 systems now belong to learning, and new ones are recorded.

**Three new rules** in `secant_court/paths.py`, all about recorded requests:

1. The askers of a service are held against each other. Where one is refused or no longer gets through while others do, the fault lies with that one. Where nobody gets through, it lies with the service.
2. A refusal is the refusing service's own decision, also where it would have asked others afterwards.
3. Where only one service asks another and no longer reaches it, what counts is whether the other is still alive.

With one asker and a refusal, both sides look the same. Such a service is never named with certainty.

**The test:** 138 newly drawn systems, seeds 2000 to 2137, six for each of 23 kinds.

- 17 kinds with a fault that were learned from, and two where nothing is broken (more visitors, and nothing at all).
- Four kinds that appear nowhere else, and that no rule was written for: a full disk (`disk_full`), a service that handles one request at a time (`one_at_a_time`), a caller that asks the same thing many times (`storm`), and a service that answers without the content (`wrong_reply`).

**Rules of this test**

- `signs.json` is fixed first. Its SHA-256 is in the list below.
- The systems are recorded after that, and scored once, with `train_ranker.py look --final` and `test`.
- The score that counts: the faulty service first, with all evidence, once for the kinds learned from and once for the four new ones. Every miss is listed.
- OpenStack-RCA-Bench, MSDS and the test shop are scored again only to see that nothing got worse. They are a second look.

**Fixed before recording**

- **Learned from:** 548 drawn systems, the test shop and its variations, 735 cases of RCAEval, and the learning parts of OpenStack-RCA-Bench (29) and MSDS (15).
- **Signs:** 53. The five new ones come from the three rules.
- **Strength:** 0.002. Of the strengths within a tenth of a point of the best, the strongest is taken.
- **When a service is named alone:** at least 94% of the belief, as before. The left-out cases would have allowed 79%, but the first test had 93% right where 98% had been promised.
- **SHA-256 of `secant_court/signs.json`:** `dfe75939c0bdd1aa5438de79aa2544c8fe27a0db25b053f9988b427aa832723d`
- **Engine mark:** `51c8cea12a8ab8c9`. Since 27 December the mark also covers the file with the weights. That was added while the systems were being recorded; it changes the mark and no answer.

## The second test, opened once on 27 December 2026, 00:37

Engine `51c8cea12a8ab8c9`, weights as fixed above. A cell is how many had the faulty service first, with all evidence.

| | Failures | Right | Among the first three | Sure | Sure and right | Weights before | Rule | BARO |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| 17 kinds learned from | 102 | 97 (95.1%) | 101 | 81 | 81 | 56 | 39 | 54 |
| 4 new kinds | 24 | 10 (41.7%) | 18 | 12 | 7 | 11 | 9 | 11 |
| Both | 126 | 107 (84.9%) | 119 | 93 | 88 | 67 | 48 | 65 |

**On the new kinds the learned order is no better than what it replaced,** and 5 of its 12 sure answers are wrong. In one of the 12 healthy systems, a busy one, it named a service with certainty, only because that service lost time.

| New kind | Right of 6 | BARO | Why it misses |
|---|--:|--:|---|
| `one_at_a_time` | 5 | 4 | A caller no longer gets through to the service, which is still alive, and is blamed for it |
| `disk_full` | 3 | 1 | No clear sign in the three misses. It says so: belief near zero |
| `storm` | 1 | 6 | Another service loses time and is blamed: one that the faulty service asks in two misses, one that it doesn't ask in three. How often a service asks is not a sign yet |
| `wrong_reply` | 1 | 0 | The answer arrives without its content, and the caller fails on it. In all five misses a caller is blamed, three times with certainty |

**Misses in the kinds learned from:** two expired credentials with one caller, one impatient caller, one slow network, one stopped service.

**Second look:** OpenStack-RCA-Bench 31 of 35 (sure 31, right 29), MSDS 16 of 16, test shop 21 of 24.

This test is used up. If its misses are used to improve Secant, new kinds and new systems have to be recorded for a third one.
