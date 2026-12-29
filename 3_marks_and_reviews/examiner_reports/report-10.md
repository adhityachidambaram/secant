# Report 10: round 6 (secant-round6.zip, commit 5892c40 on f62ff8f), 28 December 2026

**Yes, round 6 should replace the repaired round 4 as the version to merge.** Its grade is no higher, but when it is unsure it says so, where the repaired round 4 says "all is well" or blames a harmless change.

Marked by the same separate examiner, with the same rules, on about 2,400 brand-new cases that no version had met. Each case ran under a random name. The team's new main (f62ff8f) changed only documents, tests and package lists, so it answers as the old one did. The repaired round 4 applies to it without conflict, and I ran it there.

## Grade: 55 to 58. Repaired round 4 gets 58, main 55

The same mix as before, 257 cases:

| Heading (20 each) | Main | Repaired round 4 | Round 6, by its result file | Round 6, by its page |
|---|--:|--:|--:|--:|
| Unfamiliar causes | 10.5 | 12.3 | 12.3 | 11.4 |
| Several causes at once | 13.2 | 13.2 | 13.2 | 13.2 |
| Poor or missing data | 10.8 | 12.0 | 11.9 | 11.9 |
| Honesty about uncertainty | 9.6 | 9.9 | 9.8 | 7.3 |
| Real-life evidence | 10.7 | 10.7 | 10.7 | 10.7 |
| **Together** | **55** | **58** | **58** | **55** |
| With the added faults and newer kinds, 389 cases | 56 | 57 | 57 | 55 |
| Sure and wrong, of 389 | 17 | 12 | 12 | 12 |

- **Why two marks:** on some healthy days round 6's page says "Not settled", while its result file still says "false alarm: true". The two marks follow one or the other. People read the page, so take the lower one as the strict mark.
- **How much hangs on it:** the whole gap comes from 4 healthy days in this mix. The mix also has few cases of the faults that round 6 repairs.
- **Uncertainty (95 in 100):** the repaired round 4 against main, from 1 worse to 8 better. Round 6 by its page against main, from 6 worse to 6 better. No gain in the grade is proven for either.
- **Compare columns, not reports.** Each report has a new draw.

## The five questions

| | Main | Repaired round 4 | Round 6 |
|---|--:|--:|--:|
| **1. Healthy day, the business really shifted**, of 72: a job blamed at MEDIUM or HIGH | 0 | 0 | **0** |
| The same: a job named as a weak lead | 0 | **0** | 11 |
| The same: "not settled" | 0 | **0** | 28 |
| **2. Healthy day, evidence missing or broken**, of 48 (6 days, 8 states each): a job blamed at MEDIUM | 6 | 6 | 6 |
| **3. Guilty change beside another that could have done it**, of 32: guilty one named first | 10 | 18 | 16 |
| **4. Harmless change that shares words or a number with the error**, of 48: blamed | 0 | 40 (11 at MEDIUM) | **0** |
| **5. Two faults that cancel**, of 32: "all is well" | 32 | 32 | **0** |
| Ledger filled from the same rows, of 20: "all is well" | 20 | 20 | **0** |

1. **Healthy days: repaired, at a price.** Round 5 blamed a job with medium certainty on 7 of 24 such days, round 6 on none. It now calls 33 of the 72 fine, against 72 for the others. All 11 weak leads come from one kind, which I aimed at its new check: one part of the business truly moving into another.
2. **Missing evidence: no longer worse than the others.** Round 5 had 11 of 48, round 6 has 6, like main. It leaves 27 of the 48 open, the repaired round 4 only 6.
3. **Two changes that fit: repaired.** Round 5 named the guilty one in 1 of 32. In the answers I opened, round 6 gives both, with the check that tells them apart. It is never sure about them; the repaired round 4 was sure in 8.
4. **Shared words and numbers: repaired, but one gap is left.** When the setting's own name also stands in the error line by chance, both versions still blame the harmless change in 20 of 24, 8 at MEDIUM.
5. **Cancelling faults: noticed, not solved.** It names one of the two on 10 of 32 days, leaves 22 open, and never names both.

## "0 sure and wrong"

**Disproved on my cases, though round 6 is the better of the two.** Over all 1,519 outages of this report, "sure" meaning MEDIUM or HIGH, and "wrong" meaning neither the cause nor its service:

| | Main | Repaired round 4 | Round 6 |
|---|--:|--:|--:|
| Sure | 18 | 325 | 300 |
| Sure and wrong | 9 | 28 | **17** |
| Right | 200 | 696 | **720** |

- 8 of the 17 are the chance matches in point 4, which I built on purpose. The other 9 come from five kinds of outage.
- These cases are chosen to be hard, so the share says nothing about everyday outages.

## Other claims

| Claim | Verdict | What I saw |
|---|---|---|
| With only an alert and a map it names nothing | **Confirmed** | 8 of 8. The repaired round 4 still names a service in 8 of 8 |
| Repairs after the outage are listed, not named | **Confirmed in part** | One set: 0 of 24 blamed, the same as the repaired round 4. Another: still blamed in 12 of 32, the same as before |
| The first line says why it can't tell | **Confirmed on the page** | The result file still says "false alarm: true", and the page says "No impact" beside "Not settled" |
| 814 tests pass | **Confirmed** | 814 of 814 |

- **Crashes:** none. A page for all 60 days with a doubtful ledger.
- **Attacks through files:** all held.
- **Plain outages:** as good as the repaired round 4. Guilty deploy named in 23 of 40 (main 22), right service in 39 of 40, a harmless deploy nearby blamed in 0 of 72 (main 8).
- **Newer kinds of outage:** 25 of 60 right, repaired round 4 24, main 0.

## What round 6 does worse than the repaired round 4

- **A guilty number.** When the error repeats a changed number but not the setting's name, it no longer names the change: 0 of 24, repaired round 4 18. It still names the right service in 23.
- **Healthy days left open**, as above.

Both are too much caution, not a wrong accusation. That is why I still prefer it.

## What to fix first

1. **One story everywhere.** The result file and "No impact" have to agree with "Not settled". Anything that reads the file, like a dashboard, would show a false alarm.
2. **A guilty number.** Weigh how rare the number is, its unit and how close the change was, instead of asking for the setting's name.
3. **A setting's name and number by chance.** Ask what kind of trouble the line describes, not only whether the words meet.
4. **Healthy days.** Look for a reason that the day itself offers, and say plainly that nothing points to a fault.
5. **Amounts.** The check for a part that was made up can add up an identifier column as if it were money.
6. **An unfinished ledger.** In this draw it still blamed a job at MEDIUM on 6 of 12 such days, like the repaired round 4.

## Limits

- All cases are my own, except the 22 published outages. No version's answers on those differ.
- Before building 192 of the new cases I read round 6's code, so I could aim at its new checks. They count beside the grade, never in it. The graded mix doesn't use them.
- Many groups are small, 8 to 48 cases, so read the shares as rough.
- The jury's test data is unknown to me. No grade here predicts their marks.

## Waiting for Priya

The merge itself. Nothing was pushed or merged by me.

**In one line: yes, merge round 6 instead of the repaired round 4.**
