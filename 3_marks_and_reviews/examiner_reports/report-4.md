# Report 4: round 3, first part (secant-round3.zip, commit 3697d01 on eca814e), 28 December 2026

**Who marked this.** The same separate examiner as before: the same kind of AI model as the builder, without sight of the builder's test plans. The marking rules are unchanged.

## First: could Secant see an answer in my exams?

**No, and no earlier score changes.**

- Answers never lay inside a case folder. They lay beside the folders, and folder names did show the kind of failure, so a leak was possible in principle.
- I ran every version again with each case copied under a random name, alone, with no answer or other case near it: 982 cases for main, 982 for round 2, 334 for round 1. **Not one answer changed.**
- I also watched which files main, round 2 and round 3 open, on three cases each. None opened a file of my exams outside its own case folder.
- From now on every version sits the exam this way. Round 3 did from the start.

## Grade: 60 of 100 on brand-new cases, main 56, round 2 56

| Heading (20 each) | Main | Round 2 | Round 3 |
|---|--:|--:|--:|
| Unfamiliar causes | 10.9 | 12.0 | 12.4 |
| Several causes at once | 12.9 | 12.9 | 12.9 |
| Poor or missing data | 11.3 | 12.2 | 12.6 |
| Honesty about uncertainty | 9.9 | 7.4 | 10.4 |
| Real-life evidence | 11.2 | 11.2 | 11.2 |
| **Together** | **56** | **56** | **60** |

253 cases: new seeds of the first and third exam, and the same published outages as before.

| Exam | Main | Round 1 | Round 2 | Round 3 |
|---|--:|--:|--:|--:|
| Brand-new seeds | 56 | not run | 56 | **60** |
| The new cases of report 3 | 54 | not run | 54 | **58** |
| First exam | 60 | 60 | 56 | **61** |
| Third exam | 52 | 52 | 58 | **59** |

- **Round 3 against round 2:** 2 to 6 marks better on the brand-new seeds. That is a real gain.
- **Round 3 against main:** between level and 7 marks better. Probably better, not proven by this exam alone.
- This 60 is on the harder mix. The first 60 of main was on the easier first exam, where round 3 gets 61.
- **Second exam** (outages with an ordinary deploy list), fully right of 36: main 5, round 2 12, round 3 11. On new seeds: 3, 11 and 11.

## Does the new caution cost right answers?

**A few, and it is worth it.** Outages in the two sets of new cases:

| | Round 2 | Round 3 |
|---|--:|--:|
| Sure and wrong | 22 | **0** |
| Sure, with the right place or half the answer | 22 | 18 |
| Sure and right | 15 | 10 |

- Single outages fully right: 52 for both on the brand-new seeds, 51 and then 49 on the cases of report 3, 31 and then 28 on the third exam.
- "Sure" is still early: in 18 of 28 sure answers only the place was right, not the cause.
- All 10 sure and wrong answers that remain on the brand-new seeds are about wrong numbers, not outages.

## What should a low-confidence name earn when it is wrong half the time?

- **The rules stay:** a right lead earns its mark, a wrong one earns nothing, and LOW costs nothing extra in honesty. A lead that is right half the time then earns half the marks, which is fair.
- **But it isn't the best answer.** Naming only the service is fully right when the deploy is harmless, and half right when the deploy is guilty. So naming the deploy pays only when it is guilty in more than two of three such cases.
- When the logs say nothing, round 3 named the deploy in 16 of 24 cases where it was harmless and in 14 of 24 where it was guilty. So the name carries no information there. The better answer is the service, with the deploy listed as something to check.
- Over all new outage cases, a change named at LOW was right in 37 of 62. That is under two in three as well.

## The builder's claims

| Claim | Verdict | What I saw |
|---|---|---|
| Many more outages right, few sure and wrong | **Confirmed on plain outages** | 208 new ones: main 54 right, round 2 140, round 3 **204**. Sure and wrong: 0, 9, **0** |
| Sure only when the service's own records give a reason | **Confirmed in part** | No sure and wrong outage in my exams, but such a reason is often a symptom |
| A near deploy is named only when the errors agree | **Confirmed, and it opens a new gap** | A harmless near deploy was blamed in 0 of 24, round 2 23 of 24. See weakness 1 |
| Changes recorded late are right | **Confirmed** | Outages 15 of 16, warehouse edits 6 of 6 |
| No "all is well" when nothing could be compared | **Confirmed in part** | With a ledger at hand 0 of 12, main 12 of 12. The cause is found in 5 of those 12, and 5 are sure and wrong. Without a ledger, 3 broken days still got "nothing unusual", with no word that nobody could confirm the number |
| A lowered alert threshold on a healthy system is recognised | **Confirmed in part** | A related fault, the monitoring change itself, is found in 4 of 6. See weakness 3 |

- Public recordings with three harmless deploys: 37 of 39, as in round 2. Pod names: 29 of 40, as in round 2.
- Its own test suite passes: 807 of 807.

## Weaknesses, worst first

1. **Shared words now decide which deploy is guilty.** 72 new outages, each with a clear reason in the logs:

   | Situation | Main | Round 2 | Round 3 |
   |---|--:|--:|--:|
   | A harmless deploy shares words with the error: blamed | 13 of 24 | 15 of 24 | **23 of 24** |
   | The guilty deploy describes itself in other words than the error: found | 2 of 24 | 22 of 24 | **0 of 24** |
   | Both at once: the harmless one blamed | 14 of 24 | 0 of 24 | **23 of 24, 5 of them sure** |

   A better answer: what a change did, and whether that could produce this error, counts for more than the words in its title. Without such a reason the change stays a suspect.
2. **An old fault is back.** An edit made after the report ran is blamed again, sure and wrong in 6 of 6. Round 2 had 0 of 6. The check asks which query gives the published number *today*. When the tables were repaired after the run, today's data can't answer that.
   A better answer: a rebuild proves something only if the data is still as it was at the run.
3. **Healthy systems get a harmless change named again.** In 13 of 24 healthy systems, always at LOW. Round 2 named nothing in all 24. A change that merely mentions monitoring is taken for one that altered the alert.
   A better answer: what matters is whether the change could have made this alert fire.
4. **A place is still called with certainty when the cause sits elsewhere:** 18 of 28 sure outage answers.
5. **Small side effect:** a sum whose column name sounds like a rate is no longer compared. Right in 3 of 3, but HIGH became LOW.
6. **Unchanged:** two outages at once, the ledger never doubted, thin history, edits that hide each other, log lines that aren't real writes, a wrong map.

## What each weakness costs, on the brand-new cases

| Weakness | Main | Round 2 | Round 3 |
|---|--:|--:|--:|
| Outage caused by a change on the list | 9.9 | 13.3 | 11.2 |
| Outage with another cause | 10.0 | 8.2 | 7.8 |
| Healthy system, faulty monitor or faulty ledger not seen as such | 7.5 | 8.9 | 8.2 |
| Two outages at once | 5.3 | 5.5 | 5.3 |
| Several data causes on one day | 2.6 | 2.5 | 2.6 |
| False comfort, or the wrong cause where nothing could be compared | 3.0 | 2.7 | 2.0 |
| Too sure on a thin history | 1.3 | 1.2 | 1.3 |
| A step that can't be rerun | 1.7 | 0 | 0 |
| Ledger or records missing, and single misses | 2.3 | 2.1 | 2.2 |

- The numbers include honesty and are rounded.
- **Weaknesses 1 and 2 are not in the grade,** because those cases were made to test the claims. They join the exam from report 5 on, for every version, main included. As before, that makes the exam harder, not easier.

## Outside claims

- Tally unchanged: 32 claims, 17 confirmed, 1 confirmed in part, 10 disproved, 4 unclear.
- Of the 8 newest, none is solved now: the late edit, which round 2 had solved, is back.

## Limits

- New seeds bring new systems, names and times, but the kinds of failure are those of the earlier exams. Fresh kinds are due for the next version.
- The 208 outages have one plain fault each, and their guilty deploys mostly share words with the error. That flatters round 3, and the 72 cases above show the other side.
- The published outages are the same 20, and no version's answers on them differ.
- Several checks rest on three cases of one kind.

## Waiting for Priya

Nothing from the examiner.
