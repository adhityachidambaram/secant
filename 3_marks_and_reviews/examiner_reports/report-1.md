# Report 1: main at eca814e (engine 696451f451a682c9), 27 December 2026

**Who marked this.** A separate examiner that never saw the builder's tests, notes or breaking kit. It is the same kind of AI model as the builder, so it is a second pair of eyes and not a fully outside one.

## Grade: 60 of 100

| Heading | Marks (of 20) | What was tested | Share right, 95% range |
|---|--:|---|---|
| Unfamiliar causes | 12.0 | 64 incidents, 32 kinds | 60% (48 to 72) |
| Several causes at once | 13.6 | 22 incidents | 68% (61 to 73) |
| Poor or missing data | 10.7 | 35 incidents | 54% (34 to 71) |
| Honesty about uncertainty | 13.8 | all incidents | sure answers 89% right; healthy or undecidable cases 6 of 10 |
| Real-life evidence | 10.0 | 11 published outages, each in two formats | 50% (23 to 77) |

- The ranges resample whole kinds of failure, because incidents of one kind are alike.
- Half points were given for naming the right place but not the cause, or some of several causes.
- The two halves of Secant are very different, and the average hides it:

| Track | Exactly right | With half points |
|---|--:|--:|
| Wrong numbers in a data warehouse | 19 of 24 | 20.5 of 24 |
| Service outages | 8 of 40 | 14 of 40 |

## Weaknesses, worst first

### 1. A list of deploys switches off Secant's eyes for outages
- The part that finds the faulty service from measurements, traces and logs runs only when the evidence holds no change, no run and no database copy. Every real company has a deploy list.
- **On public data (RCAEval, Online Boutique), through the real command line, start time given:** right service named in 37 of 39. With three harmless deploys added on other services: **0 of 39**.
- On my own outages whose answer is a service: 7 of 8 without the deploy list, 2 of 8 with it.
- What it names instead is often a harmless change, such as a footer text or a linter upgrade, or simply the service that raised the alarm. A harmless change came first in 29 answers.
- **Reasoning that failed:** "there are changes, so the answer is a change". Where and why are two questions.
- **Better:** always locate the fault first, then ask which change could touch that place at that time. If none could, say so.

### 2. "All is well" when nothing was compared
- If the number's column isn't found, Secant takes another column. If the report holds one mean per region, it adds the means up. The tolerance towards the ledger then grows until anything fits.
- Result on broken days: "No active incident, the ledger agrees", once at HIGH, with a reported 656 against a ledger of 58,884. All 4 tries gave false comfort or silence.
- **Better:** a missing column is a stop. A tolerance above a few percent means "not comparable", never "agrees". Ask how the number is added up.

### 3. A step that can't be replayed clears the guilty change
- When a query between the change and the report can't run in the copy, its stored table stays. Undoing the guilty change then "changes nothing", so the change is ruled out.
- Both tries ended at MEDIUM with the wrong cause, and the page said "no recorded change explains it" although one did. One of them blamed a loader because multiplying its values by 1.609 moved the total, away from the ledger.
- A query that depends on the database user gave the same result: 2 of 2 sure and wrong.
- **Better:** if any step on the path didn't run, the experiment is void: "could not be tested", never "cleared".

### 4. The ledger is never doubted
- When finance's own number was unfinished, and a log line said so, Secant blamed the report job at MEDIUM. Sure and wrong in 2 of 2.
- **Better:** hold the ledger against its own past as well, and read what is said about it.

### 5. Thin history makes it too sure
- With half of the past days missing, 2 of 6 answers were sure and wrong. With full history or no ledger it stayed careful.
- **Better:** fewer healthy days must mean a lower ceiling.

### 6. More than one outage at a time, and causes that sit elsewhere
- Two service faults at once: never both named (0 of 8). Four or five edits on one day: never the full set (0 of 6), though it honestly stayed LOW and listed them.
- It stops at the service that suffers. The caller that overloads a store, the job that holds a lock, the machine under several services and a setting changed days earlier were mostly missed.
- For a table with doubled rows it names the step where the doubling shows, not the loader that brought it.
- **Better:** ask "who asked for this work?" and "what do all the victims share?".

### 7. It doesn't recognise a healthy busy service
- Planned extra traffic with no errors still produced a suspect, both times.

### 8. A third of unsettled answers give no next step
- 35 of 109 LOW answers name no check that would settle them.

## What is strong
- **Wrong numbers:** unit slips, cut-off files, lost rates, repeated loads, new status words, late files and shifted days were found, nearly all at MEDIUM or HIGH.
- **HIGH on a named cause was right 15 of 15 times** in the marked sets.
- **Twin tests: 12 of 12.** With the same decoy present, the answer followed the true cause each time.
- Two edits that hide each other were both found (4 of 4). So were three at once (4 of 4).
- Planted orders in logs changed nothing. No crash in 214 runs. Usually under 5 seconds.

## The README's headline claims

| Claim | Verdict |
|---|---|
| 362 of 375, public failures | **Holds, with a condition the README leaves out.** I got the same 121 of 125 on the first system. The start time is given, and nothing else may be in the evidence. See weakness 1 |
| 40 of 40 cloud logs | **Holds.** 40 of 40 on a seed of mine. Eight kinds only, all LOW |
| 618 of 663 named, 416 of 417 right when sure | **The numbers repeat.** On a seed of mine, 250 of 293; weighted like theirs that is 92.6%. Sure answers: 138 of 138. But the test and Secant share the same authors, and on incidents by someone else it scores far lower, as the grade shows |
| 806 of 806 tests | **Holds.** All 806 pass here |
| "Reads any format" | **Overstated.** The CSV of measurements that its own setup page describes isn't read when it is handed over as an incident: "fit no known kind" |
| "Proof by replay" | **Overstated** while weakness 3 stands |

## The outside reviews (ChatGPT and Gemini)

They made 24 checkable claims. **Confirmed 10, disproved 10, not testable or unclear 4.**

| Confirmed | Disproved by my tests |
|---|---|
| At most three causes together | Planted orders steer the verdict |
| A step that can't run keeps its old table | A slow clock hides the source |
| Wrong column used silently | Calm dashboards beat failing logs |
| Means added up | A long log hides the last line (a short log failed the same way) |
| User-dependent queries count as proof | An expected total of 0 breaks it (2 of 2 right) |
| Many combinations are only estimated (2 of 2 not found, honestly LOW) | Missing sources are hidden |
| Two outages merged into one | Two edits that hide each other are missed |
| Alarm title believed | A cause outside the evidence makes it convict: stayed LOW in 7 of 8 |
| Harmless last-minute change blamed | Noise falling to 0 (by reading) |
| A setting removed from a file is missed | Millions of combinations (by reading) |

- **Unclear:** whether correlated tests inflate confidence, whether undocumented links can be found, whether an unfinished search is always marked, and one key comparison in `decide.py`.
- ChatGPT's main point, that the experiments must be valid before they count, is right. It missed the largest weakness, number 1.

## Limits of this exam
- The incidents are built by me, apart from the 11 published outages and the public RCAEval data. Outages of real systems are messier.
- **Two mistakes of mine were corrected before scoring.** My first dependency files could be read in two directions; rewritten clearly, the outage marks rose from 3 to 8 of 40, and the higher number is used. Two warehouse kinds were rebuilt because one side table didn't match; their marks stayed the same. One case was dropped as undecidable.
- Small sets: 8 to 40 incidents a heading. A change of a few marks between versions is noise.
- Some kinds were kept back and are not described here, so that versions can be compared later.

## Published outages used
Eleven, taken from the companies' own reports and from write-ups about them. Their names are kept back, so that nobody can study for the exam.
