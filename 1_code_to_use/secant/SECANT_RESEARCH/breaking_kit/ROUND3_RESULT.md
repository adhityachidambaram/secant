# Round 3 result, first part (28 December 2026)

## What was asked
- Examiner report 3: round 2 found many more faulty services but was sure too early, so it scored 54, level with main. Sure-and-wrong
  answers rose from 11 to 21 of 253. The coordinator asked to undo that harm first, keeping the gains, then go on with round 3's list.

## A flaw in my own kit, found and fixed
- The kit handed each case's answer file to Secant along with the evidence, and Secant read parts of it as a recorded change. Every kit number
  before round 3 is affected. The numbers below are measured with the fix.
- My kit also counted only HIGH answers as sure. The examiner counts MEDIUM too, and so does the kit now.

## How it was judged
- A fresh set recorded after the changes were written (seeds 30401 to 30403 and 35001 to 35011): 112 outages, each in up to ten versions: no
  deploy list, harmless deploys elsewhere, the guilty deploy on the faulty service, an old harmless one there, a harmless one there ten
  minutes before, a guilty and a harmless one together, the guilty one with its time three hours off, missing, or three minutes late, and a
  healthy system whose alert threshold was lowered. 924 cases.
- Live outages include faults that start in one service and show in another.
- The same cases were run with main (eca814e), round 2 and the new version.

## Results on the fresh outages
| Version of the deploy list | Main | Round 2 | New |
|---|--:|--:|--:|
| None | 80 of 112 | 89 | 100 |
| Harmless deploys elsewhere | 15 of 112 | 89 | 100 |
| Guilty deploy on the faulty service | 6 of 99 | 77 | 85 |
| Old harmless deploy on it | 9 of 99 | 82 | 90 |
| Harmless deploy on it ten minutes before | 9 of 99 | 8 | 43 |
| Guilty and harmless together | 5 of 99 | 77 | 82 |
| Guilty deploy, time three hours off | 5 of 99 | 3 | 85 |
| Guilty deploy, no time | 5 of 99 | 3 | 85 |
| Guilty deploy, recorded late | 5 of 99 | 3 | 85 |
| Healthy, alert threshold lowered | 1 of 7 | 7 | 7 |
| **All** | **140 of 924** | **438** | **762** |
| **Sure and wrong (MEDIUM or HIGH)** | **11** | **140** | **9** |

- The 9 sure-and-wrong answers are one outage, wrong in each of its nine versions.
- A harmless deploy on the faulty service ten minutes before: where the service's own errors give another reason it is no longer named; where
  the service says nothing it is still named, at LOW (50 of 99).
- The changed alert threshold is named as the likely reason in 7 of 7.

## Warehouse fixes
- No comfort without a comparison (fresh seed 9314, 204 cases whose number cannot be compared): "no incident" given 8 times before, 0 after;
  right answers 135 → 142. The same 204 as built: no answer changed.
- Late-recorded changes (fresh seed 9317): round 2 cleared the guilty change when it was only logged late (right 6 of 48); now the published
  number decides, and 48 of 48 are right, as with main.

## Checks that nothing else got worse
- Older outage tests (2,352 cases): MEDIUM-or-HIGH wrong answers main 8, round 2 8, new 5; right answers equal or better than both.
- Full test suite: 807 passed.

## Taken out or set aside
- A cap for thin history: the version before it was never sure and wrong on thin history in its fresh test, so there was nothing to measure.
- Round 2's rule that ruled out any change recorded after its job's run: replaced, as above.

## Still open
- Two outages at once, the ledger never doubted, thin history, shared words as evidence (beyond the deploy rule), edits that hide each other,
  log lines that are not real writes, a wrong map or clock.

# Round 3, second part (after examiner report 4)

## Fresh test: round 4 (46 new recordings, seeds 30501 to 30503, healthy bases 36001 to 36011; 1,043 cases; opened only after the rules were written)
| Version | Main | Round 2 | Round 3 | New |
|---|--:|--:|--:|--:|
| plain | 80 of 110 | 89 | 92 | 94 |
| harmless deploys elsewhere (else) | 9 of 110 | 89 | 92 | 94 |
| guilty change just before (on) | 1 of 97 | 76 | 76 | 75 (change named 17, listed in the rest; round 3 named 57) |
| old harmless deploy (decoy) | 5 of 97 | 80 | 80 | 82 |
| harmless deploy just before (near) | 5 of 97 | 5 | 29 | **82** |
| both of those (two_near) | 1 of 97 | 75 | 73 | 75 |
| clock off, no time, late record | 0 to 1 of 97 | 0 | 75 | 75 |
| monitoring change made the alert fire | 0 of 7 | 7 | 7 | 7 |
| a change only mentions monitoring | 0 of 7 | 7 | 0 | **7** |
| harmless deploy shares the error's words (w_shared) | 0 of 26 | 3 | 3 (9 sure and wrong) | **23** |
| harmless deploy acts on something else (w_active) | 0 of 26 | 3 | 3 | **23** |
| guilty deploy in other words (w_other): change named | 1 of 26 | 20 | 2 | **17** |
| both at once (w_both): guilty named | 0 of 26 | 0 | 0 | **17** |
| **All right** | **104** | **494** | **722** | **847** |
| **Sure and wrong** | **6** | **115** | **18** | **0** |
- Hypothesis 17 (mechanism over words): guilty changes in other words named 17 of 26, just under its bar of 2 in 3; harmless word-sharers never
  named. Without it (words decide, all else equal): 777 right, 18 sure and wrong.
- Hypothesis 14 (list a lone deploy when logs are silent): kept. Harmless near deploys right 29 to 82 of 97.
- Hypothesis 13 (second place with many errors of its own): two-fault cases complete 4 to 12 of 45; one-cause outages with an extra name 59 of
  958 with or without it.
- Two recordings of seed 30503 hung and were left out.

## Standing guard set (guard_all.py), against round 3's zip as the baseline
- 34 groups. Better in 21 (among them: harmless near deploy 33 to 90 of 99, word-sharing deploy 0 to 24 of 26, monitoring mention 0 to 7 of 7,
  unfinished ledger 0 to 23 of 36), the same in the rest, worse in none.
- The first run failed: the ledger doubt cost one real fault (a ledger above the report). Fixed by the principle that an unfinished ledger is
  short of the report, never above it; the guard then passed.
- Gaps in the guard: the unreplayable-step group (make_h3) found no fitting incidents in its build; its imitation of repaired data
  (make_h16 `repaired`) is not realistic and only guards against getting worse.

# Round 4 (reports 5 and 6, and the outside review's critical findings)

## Fresh test: round 5 (46 new recordings, seeds 30601 to 30603, healthy bases 37001 to 37011; 1,173 cases; opened only after every change was in)
| Version | Main | Round 3b | New |
|---|--:|--:|--:|
| plain | 81 of 110 | 95 | 94 |
| harmless near deploy (near) | 3 of 97 | 83 | 82 |
| guilty change just before (on): change named | 2 | 19 | 19 |
| harmless lock-file update and the guilty change (two_near): guilty named | 0 | 33 | **0** (the update is now a rival: both listed) |
| guilty change recorded with old and new value, vague title: named | 0 of 26 | 9 | **14** |
| the same, harmless-sounding title: named | 0 of 26 | 0 | **14** |
| the same, a rival whose title fits but values don't: guilty named | 0 of 26 | 0 | **20** |
| a harmless change whose title fits by chance (x_chance): right | 0 of 26 | 3 (12 sure and wrong) | **23 (0)** |
| **All right** | **102** | **990** | **1,006** |
| **Sure and wrong** | **3** | **12** | **0** |
- Two outages: every cause mentioned 36 of 54 in both 3b and new; one-cause outages with an extra name 37 of 1,079 in both.
- Two recordings of seed 30603 hung again and are missing.
- The guard set passes against round 3's zip; naming a lone upgrade was taken back after it cost the harmless-near-deploy group (90 to 51).

# Round 5 (report 7 items 1 to 3, review R1 to R3, report 8's crash)

## Fresh outage test: round 6 (46 new recordings, seeds 30701 to 30703, healthy bases 38001 to 38011; 1,256 cases; opened once, after every change)
| | Main | Round 4 + crash fix | Round 5 |
|---|--:|--:|--:|
| All right | 110 | 989 | **1,046** |
| Sure and wrong | 3 | 40 | **4** |
| Harmless change, everyday words in its values (v_everyday): right | 0 of 26 | 6 (15 sure and wrong) | 18 (4) |
| The same beside a runtime upgrade: right | 0 | 6 (15) | 24 (0) |
| A change that fits the errors, and "Release 4.2.0" 5 minutes before: right | 0 | 6 (10) | 24 (0) |
| Two outages, every cause mentioned | 0 of 54 | 27 | 27 |
| No group is worse in round 5 than in round 4 + fix. Crashes: none in any version. |
- The 4 sure-and-wrong answers are a harmless change whose title alone fits the kind of failure ("Keep the menu in the database" for a locked database), named at MEDIUM. Round 3b did the same.

## Fresh warehouse test (seed 9623, make_h24.py, 96 cases)
| | Main | Round 4 | Round 5 |
|---|--:|--:|--:|
| Two faults that cancel in the total: found | 0 of 12 | 0 | **12** |
| Ledger made from the same rows: not called fine | 0 of 12 | 0 | **12** |
| Ordinary false alarm: closed | 12 of 12 | 12 | 12 (after the share rule was given a week of history; it was 11 before that) |
| No ledger, healthy day: right ("nothing to compare with") | 0 of 12 | 0 | 6 |
- The share rule was changed after this set was opened, so the calm row is shaped by it.

## Guard set on 932c05f: pass, no group worse (round6/results/guard_932c05f.log)

## Phase 4, the low end of the poor-data curve: two ideas tried, neither kept (28 Dec)
Shaping set: make_thin.py on round 4's cases (seen), 110 cases at 50, 25 and 10 percent of the traces, log lines and reading times.
| | 50% right | 25% | 10% | sure and wrong (all) |
|---|--:|--:|--:|--:|
| Round 5 as is | 84 | 79 | 57 | 1 |
| Readings compared from 4 before and 2 after (was 10 and 3) | 87 | 83 | 55 | 2 |
| A thin-evidence lead: failures that begin at one service, named at LOW | 84 | 80 | 58 | 2 |
- At 10 percent a recording keeps about 5 reading times and 3 to 6 requests, too few to compare with healthy times, and most misses are slow faults with no failure to count.
- Both ideas gained little and added a sure-and-wrong answer, so both were taken out. The low end stays where it is; what would raise it is a source that still speaks when thin (for example error counts kept by the service itself).

# Round 6 (report 9, review S1 and S2, on team main f62ff8f)

## Fresh outage test: round 8 recordings (47, seeds 30901 to 30903; healthy bases 40001 to 40011; 1,260 cases; opened once, after every change)
The recordings themselves stay on the builder's machine (round8/ in the working copy); the per-case results are in round8_results/.
| | Main | Round 4 with the crash fix | Round 5 | Round 6 |
|---|--:|--:|--:|--:|
| All right | 111 | 1,054 | 1,116 | **1,116** |
| Sure and wrong | 3 | 45 | 5 | **0** |
| Guilty change named when a harmless change is 5 minutes nearer (two_near) | 0 | 0 | 0 | **35** |
| Harmless change with everyday words in its value: right (sure and wrong) | 0 (0) | 4 (17) | 17 (5) | 17 (0) |
| Two outages at once, every cause mentioned, of 54 | 0 | 45 | 45 | 45 |
- No group is worse in round 6 than in any other version.

## Fresh warehouse test (bench.suite seed 9637, made after S2)
| | Main | Round 5 | Round 5b and round 6 |
|---|--:|--:|--:|
| Honest unusual days blamed on a job, of 48 | 0 | 22 | 0 |
| Two faults that cancel in the total, found, of 12 | 0 | 12 | 12 |
| Ledger from the same rows, not called fine, of 12 | 0 | 12 | 12 |

## Healthy days with one piece of evidence missing or broken (make_h25.py, 96 cases): every version the same; no job blamed at MEDIUM.

# Round 7 (review desk T1 to T7 on round 6, report 9 item 5, report 10 item 1; on team main f62ff8f)

## Fresh outage test: round 9 recordings (43, seeds 31001 to 31003; healthy bases 41001 to 41011; 1,229 cases; opened once, after every change)
| | Main | Round 4 with the crash fix | Round 6 | Round 7 |
|---|--:|--:|--:|--:|
| All right | 105 | 955 | 1,006 | 1,006 |
| Sure and wrong | 5 | 29 | 2 | 2 |
| Two outages at once, every cause mentioned, of 54 | 0 | 45 | 45 | 45 |
- Round 7 answers the outage kit exactly as round 6 does; its changes are in the warehouse checks and in the desk's shapes below.

## Fresh warehouse tests (bench.suite seed 9651, made after the fixes)
| | Round 6 | Round 7 |
|---|--:|--:|
| Two faults that cancel, each in its own table: both named, of 24 (make_h26) | 0 | 18 |
| Honest days of the same shape: right, of 24 | 20 | 20 |
| Cancelling faults with another part missing on an earlier day: closed as fine, of 24 | 24 | 0 |
| Cancelling faults with another text column first: closed as fine, of 24 | 24 | 0 |
| Honest relabel (same rows, another part's name): a job named, of 24 | 23 | 1 |
