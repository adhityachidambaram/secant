# Report 5: round 3b (secant-round3b.zip, commit 2e70cb9 on eca814e), 28 December 2026

**Who marked this.** The same separate examiner: the same kind of AI model as the builder, without sight of the builder's test plans. Every version sat every case under a random name, alone.

## Grade: 57 of 100, main 55, round 3 (first part) 59

Same mix as report 4, brand-new seeds, 253 cases. This is the column to compare with the 60 of report 4.

| Heading (20 each) | Main | Round 3 | Round 3b |
|---|--:|--:|--:|
| Unfamiliar causes | 10.0 | 12.3 | 11.7 |
| Several causes at once | 14.3 | 13.7 | 13.7 |
| Poor or missing data | 10.6 | 12.0 | 11.6 |
| Honesty about uncertainty | 9.2 | 10.2 | 9.0 |
| Real-life evidence | 11.2 | 11.2 | 11.2 |
| **Together** | **55** | **59** | **57** |

With the faults found in reports 3 and 4, and 15 kinds of failure no version had met, 345 cases:

| Heading (20 each) | Main | Round 3 | Round 3b |
|---|--:|--:|--:|
| Unfamiliar causes | 10.7 | 11.9 | 12.0 |
| Several causes at once | 14.3 | 13.7 | 13.7 |
| Poor or missing data | 11.2 | 12.0 | 11.8 |
| Honesty about uncertainty | 8.5 | 9.0 | 8.8 |
| Real-life evidence | 11.2 | 11.2 | 11.2 |
| **Together** | **56** | **58** | **58** |

How sure these differences are (95 in 100):

| | Same mix | With the additions |
|---|---|---|
| Round 3b against main | 3 worse to 7 better | 2 worse to 6 better |
| Round 3b against round 3 | 6 worse to level | 3 worse to 2 better |

- **Round 3b against main:** probably a little better, not proven.
- **Round 3b against round 3:** a little worse on the old mix, level on the wider one.
- **Older exams:** first exam 58 (main 60, round 3 61), third exam 58 (main 52, round 3 59).
- **Second exam,** new seeds, fully right of 36: main 6, round 3 11, round 3b 5. Round 3b has the right service without the change in 12 more.
- **Sure and wrong,** of 345: main 20, round 3 18, round 3b 15. One of the 15 is an outage, the others are wrong numbers.

## Would I merge it? Not yet

- **For:** it stopped blaming a deploy because of shared words, it finds the faulty service far more often than main, and it names no change on healthy systems (main 11 of 11).
- **Against:** it names a guilty deploy less often than main on plain outages, an edit made after the run is still blamed with certainty, and the new ledger doubt reassures people on days when the report really is wrong.
- If one had to be merged today, I would take round 3b before round 3 and before main. Nothing forces that today.

**What would change my answer:** weaknesses 1, 2 and 3 below solved, with a gain over main that is larger than the uncertainty.

## The weakest point that GPT and Gemini both named

**They are right.** What a change did is read from its title alone. 112 new outages; in each one the guilty change also recorded its old and new value, and the logs named the reason:

| The guilty change is named | Main | Round 3 | Round 3b |
|---|--:|--:|--:|
| Plain title | 12 of 16 | 15 of 16 | **5 of 16** |
| Vague title | 5 of 32 | 0 of 32 | **0 of 32** |
| Misleading title | 4 of 32 | 0 of 32 | **0 of 32** |
| Plain title, with a second change on the same service that sounds able to do it | 12 of 32 | 20 of 32 | **10 of 32** |

- **What it costs:** half the mark of every such outage. Round 3b still finds the right service in 107 of 112, and stops there.
- **How sure it is:** of the 64 with a vague or misleading title, 22 answers were sure of the service, none of a wrong cause.
- **The rival change is never blamed** by round 3b (0 of 32). Round 3 blamed it in 10, 3 of them sure. That part is a real gain.
- **A title that fits by chance** while the logs state another reason: the harmless change is blamed in 18 of 24, always LOW. Main 4 of 24, round 3 22 of 24.
- **A guilty change whose title sounds harmless:** named in 0 of 24. Main 10 of 24, round 3 11 of 24.

These cases test a claim, so they are not in the grade.

## The builder's claims

| Claim | Verdict | What I saw |
|---|---|---|
| A harmless deploy that shares words is no longer blamed | **Confirmed** | 0 of 24 and 0 of 24 with rivals. Round 3 blamed 23 and 23 |
| A guilty deploy in other words is found, 17 of 26 | **Confirmed in part** | 6 of 24 and 6 of 24. Better than round 3 (0) and main (3) |
| Edits after the run are no longer blamed, 101 of 101 | **Disproved** | Still blamed in 6 of 6, 5 of them at HIGH, as in main |
| Changes recorded late are right | **Confirmed** | Warehouse edits and reruns 6 of 6 |
| Merely mentioning monitoring isn't blamed | **Confirmed** | 0 of 3 blamed. But an alert rule that really changed is recognised in 0 of 5; main and round 3 saw 2 |
| Both causes of two outages are named, 12 of 45 | **Not seen** | 0 of 15. One of the two in 7, only a place in 7, nothing in 1. Round 3 had one of the two in 14 |
| The ledger is doubted when it is the odd one out | **Confirmed in part, with a serious side effect** | See weakness 3 |
| None sure and wrong | **Disproved** | 15 of 345 |

- Its own test suite passes: 807 of 807.
- Public recordings with harmless deploys: 37 of 39. Pod names: 29 of 40. Published outages: no answer changed.

## Weaknesses, worst first

1. **It holds back the guilty deploy.** On 208 plain outages it nearly always finds the service and blames no harmless deploy, but often doesn't name the guilty one:

   | Guilty deploy named | Main | Round 3 | Round 3b |
   |---|--:|--:|--:|
   | Ordinary case | 24 of 40 | 38 of 40 | **12 of 40** |
   | Recorded late | 6 of 16 | 16 of 16 | **6 of 16** |
   | A clock is off | 10 of 16 | 16 of 16 | **6 of 16** |
   | A second deploy nearby | 11 of 16 | 16 of 16 | **5 of 16** |

   A better answer: a title is the weakest description of a change. What was recorded as changed, and what the errors then say, comes first. When that agrees, the change should be named whatever its title.
2. **An edit made after the report ran is blamed, sure and wrong,** in 6 of 6.
   A better answer: a cause comes before its effect. An edit after the last run that wrote the number can't have caused it.
3. **The ledger doubt can calm people wrongly.** 60 new days, 24 with a wrong ledger and 36 with a wrong report:

   | | Main and round 3 | Round 3b |
   |---|--:|--:|
   | Ledger wrong: says so | 0 of 24 | **14 of 24** |
   | Ledger wrong: blames a job, at MEDIUM | 24 of 24 | 10 of 24 |
   | Report wrong: says "no active incident, the ledger itself is in doubt" | 0 of 36 | **27 of 36** |
   | Report wrong: finds the cause | 3 of 36 | 1 of 36 |

   In all 36 a log line said that something was skipped or read twice. Before, those days got a wrong job. Now they get reassurance, which is worse for the reader.
   A better answer: a log that says work was left out is evidence about that job. While it is unexplained, "no active incident" isn't open as an answer, only "report and ledger disagree, and I can't tell which is wrong".
4. **One healthy quiet day is accused at MEDIUM** by every version, for a gap between report and ledger far below 1 percent.
5. **A place is called with certainty where the cause isn't known:** 11 of 20 sure outage answers.
6. **Unchanged:** two outages at once, thin history, edits that hide each other.

## What each weakness costs, on the 345 cases

| Weakness | Main | Round 3 | Round 3b |
|---|--:|--:|--:|
| Outage caused by a change on the list | 9.4 | 11.9 | 12.0 |
| Outage with another cause | 10.5 | 8.3 | 7.8 |
| Healthy system, faulty monitor or faulty ledger not seen as such | 8.3 | 8.2 | 9.2 |
| Two outages at once | 5.2 | 5.8 | 5.9 |
| Wrong numbers with another cause | 4.5 | 4.2 | 3.8 |
| False comfort, or the wrong cause where nothing could be compared | 2.0 | 1.0 | 1.0 |
| Too sure on a thin history | 1.2 | 1.1 | 1.1 |
| Ledger or records missing | 1.0 | 1.0 | 1.0 |
| Several data causes on one day | 0.7 | 0.7 | 0.7 |
| A step that can't be rerun | 1.3 | 0 | 0 |

Honesty is included, and the numbers are rounded.

**About the healthy row:** round 3b often says "I name nothing" there, but not that the system is healthy. If that counted as right, round 3b would get 60 on the same mix and round 3 would get 60 too.

## A mistake of mine, corrected

- When the right answer was a service, naming a harmless change on that service counted as fully right. It now counts as "place only".
- This moves the brand-new scores of report 4 by less than half a mark: main 56.0, round 2 55.4, round 3 59.3. The first and third exam don't change. Round 2's 54 in report 3 stays 54.
- All scores above use the corrected marking, for every version.

## Outside claims

44 so far: 24 confirmed, 6 confirmed in part, 10 disproved, 4 unclear. The newest 12 are in outside-claims-3.md.

## Limits

- The 15 new kinds have few cases each, so a single kind says little.
- The claim cases show that a weakness is real, not how often it happens in life.
- The published outages are the same 20 as before and have now been used four times. Report 6 replaces five of them, because the team already knew them.
- On some ledger days the evidence doesn't settle which side is wrong. There "can't tell" earns full marks too.
- In all 112 title outages the old and new value were recorded. Real deploy lists often lack them, and then the service alone can be the best answer.

## Next

A wider exam for the next version: more kinds of failure, missing and contradicting evidence step by step, cases where the only right answer is "not enough evidence", and attacks through evidence files. The five headings stay, and the new measures stand beside them.

## Waiting for Priya

Nothing from the examiner.
