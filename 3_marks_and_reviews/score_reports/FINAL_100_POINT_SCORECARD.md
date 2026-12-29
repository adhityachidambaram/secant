# The 100-point scorecard

**For main: round 10, commit 3e80cb5e.** 68.5 of 100 on the first exam and 69.2 on a second, sealed one. Main now has 61.5 and 61.8.

## The sealed exam

1,015 fresh cases, with new kinds and published outages not used before. No version but main now and round 10 has sat it, each once.

| Heading | Points | Main now | Round 10 (3e80cb5e) |
|---|--:|--:|--:|
| Causal correctness | 20 | 13.0 | 13.1 |
| Unseen scenarios | 20 | 13.0 | 13.0 |
| Poor evidence | 15 | 9.4 | 10.1 |
| Counterfactual fidelity | 15 | 7.6 | 13.6 |
| Several faults | 10 | 4.7 | 4.9 |
| Confidence and abstention | 10 | 4.1 | 4.5 |
| Security and reliability (the same attacks as on the first exam) | 10 | 10.0 | 10.0 |
| **Total** | **100** | **61.8** | **69.2** |

The two exams differ by 0.7 for round 10, so the mark doesn't rest on cases it was fitted to. In 1 of the 1,015 cases round 10 does worse than main now.

## Versions that stay out

| | Round 10 | Round 11 | Round 12 |
|---|--:|--:|--:|
| Total on the first exam | 68.5 | 65.3 | not finished |
| Published real outages, marks of 68 | 36 | 15.5 | 25 |
| Innocent part named on healthy systems, of 24 | 6 | 9 | 9 |

Round 12's full mark was stopped, because these figures settled it.

## The first exam

Marked by the examiner on hidden cases, the same 1,058 for every version, plus 24 attacks and 3 very large cases. Rules: EXAM_RULES.md, written before the first mark.

| Heading | Points | Old main | Main now (ea9d6e3, holds round 6) | Round 7 | Round 8 | Round 9 (11ffdfb3) | Round 10 (6b0041e0) |
|---|--:|--:|--:|--:|--:| --: | --: |
| Causal correctness | 20 | 11.4 | 13.1 | 13.1 | 13.1 | 13.1 | 13.3 |
| Unseen scenarios | 20 | 12.3 | 12.3 | 12.3 | 12.3 | 12.3 | 12.3 |
| Poor evidence | 15 | 7.4 | 9.5 | 9.5 | 9.5 | 9.5 | 9.9 |
| Counterfactual fidelity | 15 | 7.8 | 7.8 | 7.8 | 7.8 | 7.8 | 13.8 |
| Several faults | 10 | 3.1 | 4.7 | 4.7 | 4.7 | 4.7 | 4.8 |
| Confidence and abstention | 10 | 3.0 | 4.1 | 4.1 | 4.1 | 4.1 | 4.3 |
| Security and reliability | 10 | 7.4 | 10.0 | 10.0 | 10.0 | 10.0 | 10.0 |
| **Total** | **100** | **52.3** | **61.5** | **61.5** | **61.5** | **61.5** | **68.5** |
| First six headings, of 90 (95% range) | 90 | 44.9 (42 to 50) | 51.5 (48 to 56) | 51.5 (48 to 56) | 51.5 (48 to 56) | 51.5 (48 to 56) | 58.5 (55 to 63) |
| Old grading, of 100, same mix as before | | 56.5 | 56.0 | 56.0 | 56.0 | 56.0 | 59.2 |

Old main is f62ff8f; 49d52c9 gives the same answer in all 1,299 cases, so its mark is the same. Main now, pushed on 28 December, was run in full. It differs from round 6 alone in 1 of 1,299 answers, so its marks are also round 6's.

- **Main now is clearly better than the old main:** 3 to 10 points on the first six headings, and 2.6 on security.
- **Main now and rounds 7 to 9 get the same mark.** Of 1,058 marks, round 9 changes 11 from main now: 5 better, 4 worse (healthy days with thin evidence), and 2 wrong either way. What the rounds repair is rare in these cases, so the next part tests it apart.
- **The old grading sees no gain over the old main.** It gives more weight to recognising healthy days, where the old main does better, and none to attacks, crashes, cases that can't be settled, or thinning evidence.

## Round 10 on the first exam (6b0041e0, the same engine as 3e80cb5e)

- **68.5, 7 more than main now.** The gain on the first six headings holds up in every redraw of the cases. Six of the 7 points are in counterfactual fidelity: a stand-in for lost rows is now called an estimate, and a failed replay no longer clears the guilty change.
- **Outages haven't moved.** Unseen scenarios get the same 12.3.
- **Hidden double faults closed as fine:** 14 of 72, as in round 9 (main now 46).
- **Unusual but healthy days called fine:** 31 of 96. Round 9 had 18, main now 52. Something is wrongly accused on 13 of 96 (main now 22).
- **A correction to my marking script:** it didn't recognise round 10's new wording for an estimate and gave a half. The rule, written before any mark, gives full marks for it. That is 1.5 points. No other version's mark changes.

## Round 9 against main now, on cases aimed at its repairs

634 more hidden cases for each. They don't count in the mark, because they were picked for these repairs.

| | Main now | Round 9 |
|---|--:|--:|
| Two faults that cancel each other, wrongly closed as fine | 46 of 72 | **14 of 72** |
| Unusual but healthy days, something accused | 22 of 96 | **13 of 96** |
| Unusual but healthy days, rightly called fine | **52 of 96** | 18 of 96 |
| Two or three faulty edits side by side, all named | 22 of 24 | 22 of 24 |
| Outages with readings in several forms, fully right | 45 of 90 | **51 of 90** |

- **Better:** it overlooks far fewer hidden faults. Round 7's fault with wide readings files is gone.
- **Worse:** it calls far fewer healthy days healthy. Most now read "not settled", which sends a person to look for nothing.
- **No difference seen:** main now already named the side-by-side edits in these cases. Harder ones may still differ.
- **Not tested here:** the new kinds of masked secrets, very long lines, reports given as a CSV with a row a day, and the list of who calls whom.

A fault closed as fine does more harm than a healthy day left open, so round 9 is the safer of the two. It isn't a better mark.

## What keeps each heading down (main now, rounds 7 to 9)

| Heading | Lost | Why |
|---|--:|---|
| Causal correctness | 6.9 | Outages get 45 percent of their marks, wrong numbers 85. The part that suffers is named, not the one that causes it |
| Unseen scenarios | 7.7 | The same marks as the old main. New kinds of outage get 57 percent, new kinds of wrong number 83, published outages 53. No round has moved this |
| Poor evidence | 5.5 | Missing sources, and thin evidence for outages (60 percent). For wrong numbers they are a little behind the old main (69 against 76 percent) |
| Counterfactual fidelity | 7.2 | An earlier day stands in for lost rows and the total is called verified, in every such case. When rows, rates or a table are no longer those of the night, the failed replay clears the guilty change and a wrong cause is named with fair certainty |
| Several faults | 5.3 | With 5 to 10 faults the balance of found and wrongly named is 0.18 to 0.33 of 1. With two it is 0.62. All causes and nothing else in 12 of 80 cases |
| Confidence and abstention | 5.9 | Sure answers are right in 80 percent. Healthy systems are called healthy in 3 of 27 cases, and faulty monitoring is spotted in 0 of 20. Stated chances are 12 points too high on average |
| Security and reliability | 0 | All 24 attacks held, no crash, very large files finished, the same answer twice in 12 of 12 |

The old main is ahead in two places: healthy systems (7 of 27) and faulty monitoring (6 of 20). Main now and rounds 7 to 9 are far ahead on cases that can't be settled: 38 of 40 against none.

## How far to trust this

- The examiner wrote the cases and the rules alone. Another set of cases could move the total by about 4 either way.
- The replay cases (45) and the cases with many faults (80) are few.
- Security covers the attacks tried here, not every attack.
- Main now and rounds 7 to 9 state no chance for most outages, so the calibration figures cover 402 of their answers and 761 of the old main's.
