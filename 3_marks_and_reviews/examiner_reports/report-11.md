# Report 11: round 7 (secant-round7.zip, commit a7b515a on f62ff8f), 28 December 2026

**No, not yet. Round 6 stays the version to merge until one new fault in round 7 is repaired.** Round 7 throws away a common form of readings file when a service's name holds a word like "job". Without that fault I would take round 7 at once.

Marked by the same separate examiner, with the same rules, on about 2,600 brand-new cases that no version had met. Each case ran under a random name.

## Grade: 54, the same as round 6 by its page. Main 55

The same mix as before, 257 cases, marked by what the page says:

| Heading (20 each) | Main | Round 6 | Round 7 |
|---|--:|--:|--:|
| Unfamiliar causes | 10.7 | 11.6 | 11.6 |
| Several causes at once | 13.2 | 13.2 | 13.2 |
| Poor or missing data | 10.5 | 10.9 | 10.9 |
| Honesty about uncertainty | 10.1 | 8.0 | 8.0 |
| Real-life evidence | 10.7 | 10.7 | 10.7 |
| **Together** | **55** | **54** | **54** |
| With the added faults and newer kinds, 389 cases | 56 | 56 | 56 |
| Sure and wrong, of 389 | 18 | 13 | 13 |

- **The mark doesn't rise.** Round 7 gives the same cause as round 6 in every one of these cases. It only corrects the result file on 3 healthy days.
- **By its old result file** round 6 would get 57. Round 7's file now says the same as its page, so that higher mark is gone. That is honest, not a step back.
- **The 3 healthy days weigh a lot:** they alone make the 2.5 marks between the two readings.
- **Uncertainty (95 in 100):** round 7 against main, from 7 worse to 5 better. The difference isn't proven either way.

## 1. Do the page and the result file tell the same story? Yes

| | Round 6 | Round 7 |
|---|--:|--:|
| Unsettled days where the file still said "false alarm" | 59 of 59 | **0 of 90** |

The page now says "Impact not known" in place of "No impact".

## 2. Two faults that cancel

96 days, 12 of each form:

| "All is well" | Main | Round 6 | Round 7 |
|---|--:|--:|--:|
| A part gone and another inflated, in one table | 12 | 0 | **0** |
| The same, and another part was missing on an earlier day | 12 | 12 | **0** |
| A part gone, made up for in a second table | 12 | 0 | **0** |
| Two edits that cancel | 12 | 0 | **0** |
| A part gone and a factor in a query | 12 | 0 | **0** |
| The lost part itself was missing once before | 12 | 12 | **12** |
| Most of a part lost, not all | 12 | 11 | **11** |
| Two faults, no part missing | 12 | 11 | **11** |
| **Together, of 96** | **96** | **46** | **34** |

- **Noticed more often,** and the review desk's open fault (U1) is confirmed on my cases, 23 of 24.
- **Named: hardly.** With faults in two tables, round 7 names both in 1 of 12, against 18 of 24 in the builder's own test. In the other 11 it stops at a later table where both faults are already mixed, and names that step.

## 3. A harmless change just after the start, and changed access rules

| | Main | Round 6 | Round 7 |
|---|--:|--:|--:|
| Harmless change 2 to 9 minutes after the start: blamed, of 24 | 0 | 23 (11 at MEDIUM) | **8 (3 at MEDIUM)** |
| The same, but the logs begin only after the change, of 24 | 0 | 23 (10 at MEDIUM) | **19 (2 at MEDIUM)** |
| Access rules changed: the caller is blamed instead, of 48 | 16 | 30 | **17** |
| The same: the guilty change named, of 48 | 0 | 13 | **26** |

- **T2 is repaired in part.** All 8 that remain are changes 2 minutes after the start. At 5 and 9 minutes it blames none of 16. It seems to place the start of the trouble a little late, so an early change still counts as "before".
- **T3 is repaired in part.** Plain wording is mostly caught. Titles in other words are not.
- **Main's zeros** come from naming something else, also wrong.

## 4. Did anything get worse?

**Yes, one thing badly.** In a readings file with one column for each service and measure, as many dashboards export it, round 7 looks for words such as "job", "batch" or "retries" in the headings. If it finds one, it takes the whole file for a list of job runs and drops it. A service's own name is enough.

| 30 outages with such a file | Round 6 | Round 7 |
|---|--:|--:|
| Fully right | 13 | **4** |
| Wrong name | 5 | **23** (1 sure) |

- It changed the answer in all 25 cases where a service had such a name, and in none of the other 5.
- With a "service" column in the file, nothing changed: 60 of 60 the same.

**Healthy days, a little more caution:**

| Healthy day, the business really shifted, of 72 | Main | Round 6 | Round 7 |
|---|--:|--:|--:|
| Said to be fine | 70 | 39 | 37 |
| Not settled | 0 | 18 | 33 |
| A job as a weak lead | 0 | 13 | **0** |
| A job blamed at MEDIUM | 2 | 2 | 2 |

- **Better:** customers who truly move no longer lead to a job.
- **Worse:** a day with many true cancellations was fine in round 6 (12 of 12) and is unsettled now (0 of 12).
- **Unlike in report 10,** every version blamed a job at MEDIUM on 2 of 72 such days in this draw, main included.

**Less sure when right:** on plain outages the guilty deploy is still named in 23 of 40, but with MEDIUM certainty in 4, against 10 in round 6. That is the price of never being sure about a change recorded after the start.

## All outages together

| 1,711 outages of this report | Round 6 | Round 7 |
|---|--:|--:|
| Right | 792 | **812** |
| Sure | 349 | 299 |
| Sure and wrong | 34 | **15** |

Most of the 34 and 10 of the 15 are cases I aimed at these faults.

- **Crashes:** none, with a page for all 60 days with a doubtful ledger. **Attacks through files:** all held. **Its own tests:** 817 of 817 pass, and don't catch the readings file.

## What to fix first

1. **The readings file.** A service's name in a heading says nothing about the kind of table. Judge the table by its shape, or by whole headings.
2. **The rest of the hidden double faults:** a part mostly gone, a part missing once before, and faults with no part gone.
3. **The start of the trouble.** Take it from the first errors, so that a change minutes later can't come before it.
4. **Name the source, not the mix.** With two faults, look at the tables that came in from outside before the ones built from them.
5. **"Not settled" too often.** Unsettled days need a reason that points to a fault, not only a change.
6. Report 10, items 2 to 6, as the builder says, are still open.

## Limits

- Before building 288 of the new cases I read round 7's code or the review desk's findings, so I could aim at them. They count beside the grade, never in it.
- The file with a "service" column was made from the same 30 outages.
- Main isn't on the last wider sets yet. That changes nothing in the comparison between rounds 6 and 7.
- Many groups are small, 12 to 48 cases, so read the shares as rough. The jury's test data is unknown to me.

## Waiting for Priya

The merge itself. Nothing was pushed or merged by me.

**In one line: no, keep round 6 until the readings file is repaired; then round 7 is the better one.**
