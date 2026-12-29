# Report 3: round 2 (secant-round2.zip, commit 9371c5e on eca814e, engine 3c9c877ad4716926), 28 December 2026

**Who marked this.** The same separate examiner as before: the same kind of AI model as the builder, without sight of the builder's test plans. The builder's own cases were not used. The marking rules are unchanged.

## Grade: 54 of 100, level with main on the same new cases

Round 2 finds many more faulty services. It is also sure far too early, and the two nearly cancel out.

**All new cases together** (253: new seeds of the first and third exam, and 20 published outages told in two ways):

| Heading (20 each) | Main | Round 2 |
|---|--:|--:|
| Unfamiliar causes | 10.5 | 11.6 |
| Several causes at once | 12.9 | 12.2 |
| Poor or missing data | 9.9 | 11.7 |
| Honesty about uncertainty | 9.9 | 7.2 |
| Real-life evidence | 11.2 | 11.2 |
| **Together** | **54** | **54** |

**Each exam apart:**

| Exam | Main | Round 1 | Round 2 | Round 2 against main |
|---|--:|--:|--:|---|
| First exam, the one behind the 60 | 60 | 60 | 56 | between 11 worse and 2 better |
| First exam, new seeds | 59 | not run | 53 | |
| Third exam, harder | 52 | 52 | 58 | between 1 and 12 better |
| Third exam, new seeds | 52 | not run | 58 | |

- The 54 can't be set against the earlier 60. As announced, the new exam also counts false comfort and steps that can't be rerun, for main too.
- The ranges say what other kinds of failure could have given. For all new cases together the range is from 5 worse to 4 better, so level is the honest word.
- The third exam shares its cases for "several causes" and its twin tests with the first exam's new seeds.
- **Second exam** (outages with an ordinary deploy list): 12 of 36 fully right, where main and round 1 had 5. On new seeds 10 of 36, main 4.
- **Held-back cases:** 13.5 of 30 points, main 9.

## The builder's claims, tested on 208 new outages and further cases

| Claim | Main | Round 2 | Verdict |
|---|--:|--:|---|
| Finds the faulty service among harmless deploys | 0 of 40 | 37 of 40 | **Confirmed**, none sure and wrong |
| The same, on public recordings with three harmless deploys added | 0 of 39 | 37 of 39 | **Confirmed.** Equal to its result with no deploys |
| Names the deploy on the faulty service that came just before | 19 of 40 | 38 of 40 | **Confirmed** |
| Never blames an old harmless deploy there | 4 of 24 blamed | 0 of 24 blamed | **Confirmed** |
| No longer blames an edit made after the report ran | 6 of 6 blamed | 0 of 6 blamed | **Confirmed**, but it then stops one step after the true source, at MEDIUM, in 6 of 6 |
| A step that can't be rerun no longer clears the guilty change | 0 of 12 right | 12 of 12 right | **Confirmed.** I saw no harmless edit named instead |

- "None sure and wrong" holds when the fault starts in the service that shows it. It doesn't hold across my exams: see weakness 1.
- **Pod names without traces:** the right service in 29 of 40, none before. The other 11 name nothing.
- Its own test suite passes: 807 of 807.

## The two risks are real

**Harmless deploys close in time**

| Situation | Main | Round 2 |
|---|---|---|
| Harmless deploy on the faulty service in the 30 minutes before, while the logs state another cause | blamed in 4 of 24 | **blamed in 24 of 24, 10 of them sure** |
| Harmless deploy on a service that only suffers | blamed in 1 of 24 | blamed in 0 of 24, right service in 23 |
| A guilty and a harmless deploy on the faulty service, both within 30 minutes | right change in 7 of 16 | right change in 1 of 16, mostly only the service is named |

**Wrong or missing times**

| Situation | Main | Round 2 |
|---|---|---|
| The deploy's clock is hours off | right change in 8 of 16 | 0 of 16, the service is named each time |
| The deploy has no time | 5 of 8 | 0 of 8, the service is named each time |
| The deploy is recorded a few minutes after the trouble began | 3 of 16 | 9 of 16 |
| A guilty edit is recorded late, after the job's run | right in 3 of 3 | **cleared in 3 of 3** |
| The job was run again by hand, and only the log says so | right in 3 of 3 | **cleared in 3 of 3** |
| The run has no time, or the second run is recorded | right in 6 of 6 | right in 6 of 6 |

## Weaknesses, worst first

1. **Sure about the place where it hurts, when the cause is elsewhere.** Sure and wrong answers of all kinds rose from 11 to 21 of the 253 new cases. Main was never sure about an outage. Round 2 was sure in 31 answers on the new cases: 9 right, 11 half right, 11 wrong. The usual mistake: a service is loud because of a change made to another one.
   A better answer: a strong symptom shows where the trouble is felt. Certainty about the cause also needs a reason why it started there.
2. **Nearness in time counts as proof.** One deploy in the last 30 minutes becomes the cause, even when the logs state a different one.
   A better answer: time and place make a suspect. What the service itself reports has to agree, or at least not contradict it.
3. **One recorded time can clear a guilty change,** although the log or the published table shows that it was in place.
   A better answer: records that contradict each other are a conflict to report, not a reason to clear.
4. **A faulty monitor is no longer recognised.** Main named the monitoring change in the first exam. Round 2 names nothing there.
5. **A busy, healthy system is no longer accused, but isn't called healthy either.** That is progress, and it gets no mark under the fixed rules. If "can't tell" counted there and for the faulty monitor, the total would be 57 instead of 54, with main still at 54.
6. **Unchanged:** comfort when nothing was compared, the ledger never doubted, too sure on a thin history, two outages at once.

## What each weakness costs

| Weakness | Main, first exam | Round 2, first exam | Main, third exam | Round 2, third exam |
|---|--:|--:|--:|--:|
| Outage caused by a change on the list | 13.2 | 18.0 | 5.2 | 4.8 |
| Outage with another cause | 9.5 | 6.4 | 12.4 | 9.6 |
| Healthy system, faulty monitor or faulty ledger not seen as such | 6.1 | 8.3 | 9.4 | 9.3 |
| Two outages at once | 5.2 | 5.3 | 5.5 | 6.5 |
| False comfort when nothing was compared | not in it | not in it | 5.3 | 5.1 |
| A step that can't be rerun | not in it | not in it | 3.6 | 0 |
| Several data causes on one day | 1.6 | 1.5 | 2.8 | 2.7 |
| Too sure on a thin history | 2.0 | 1.7 | 1.5 | 1.4 |
| Ledger or records missing, and single misses | 2.2 | 1.9 | 2.0 | 2.0 |

- Rounded, so a column can miss its total by up to half a mark. The numbers include what each weakness costs in honesty.
- **Marks lost where the evidence can't settle the answer:** at most 0.6 in the first exam, as before. In the third I read the published incidents and the main kinds that Secant missed, and found none. I didn't read every case by hand.

## Outside claims

- Tally unchanged: 32 claims, 17 confirmed, 1 confirmed in part, 10 disproved, 4 unclear.
- Of the 8 newest, round 2 solves one: the edit made after the run. The others give the same answers as before.

## What stays strong

- HIGH on a named cause: right in 19 of 21 on the new cases, main 17 of 19. The same two were missed by both, where nothing had been compared.
- Twin tests: 12 of 12.

## Limits

- The cases are mine, on simulated systems, apart from 20 published outages and 39 public recordings. They show weaknesses, not how often each occurs in real companies.
- The 208 outages have one plain fault each. They are easier than the exams, so 37 of 40 is not a pass rate for real incidents.
- The published outages were told from their reports with only a few log lines each. No answer on them changed.
- Several tests of wrong times rest on three cases of one kind.

## Waiting for Priya

Nothing from the examiner.
