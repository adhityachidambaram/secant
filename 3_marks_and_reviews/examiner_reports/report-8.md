# Report 8: round 4 (secant-round4.zip, commit e4dba7d on eca814e), 28 December 2026

Marked by the same separate examiner, with the same rules, on brand-new cases that no version had met. Each case was run under a random name.

## Grade: 55 of 100, main 53, round 3 57, round 3b 55

Same mix as before, 257 cases, with the published outages repaired in report 6:

| Heading (20 each) | Main | Round 3 | Round 3b | Round 4 |
|---|--:|--:|--:|--:|
| Unfamiliar causes | 10.3 | 12.2 | 11.7 | 11.7 |
| Several causes at once | 12.9 | 12.9 | 12.9 | 12.9 |
| Poor or missing data | 10.2 | 11.3 | 10.9 | 10.9 |
| Honesty about uncertainty | 9.3 | 10.1 | 8.8 | 8.8 |
| Real-life evidence | 10.7 | 10.7 | 10.7 | 10.7 |
| **Together** | **53** | **57** | **55** | **55** |
| With the added faults and 25 newer kinds, 389 cases | 54 | 57 | 55 | 55 |

- **This draw is harder:** every version scores about 2 lower than in report 5. Compare columns, not reports.
- **Round 4 against round 3b:** the same mark. What it repaired lies almost wholly outside this mix.
- **Round 4 against main:** 3 worse to 7 better (95 in 100). A better grade isn't proven.
- **Round 4 against round 3:** 6 worse to level.
- **Ten kinds written for this report,** 40 cases: main 26.5 points, round 3 26, round 3b 25, round 4 25.5.
- **Sure and wrong,** of 389: main 21, round 3 24, round 3b 21, round 4 19. Of these, 5 are outages in each newer round, none in main.

## Does it still hold back the guilty deploy?

**Less, but still in nearly half of the plain outages.** 208 new ones:

| Guilty deploy named | Main | Round 3 | Round 3b | Round 4 |
|---|--:|--:|--:|--:|
| Ordinary case, of 40 | 18 | 39 | 13 | **22** |
| Recorded late, of 16 | 4 | 16 | 4 | **8** |
| A clock is off, of 16 | 11 | 16 | 6 | **10** |
| A second deploy nearby, of 16 | 11 | 16 | 4 | **6** |
| No time recorded, of 8 | 4 | 8 | 2 | **4** |
| **Harmless deploy blamed, of 72** | 7 | 0 | 0 | 0 |

- When it doesn't name the deploy, it names the right service in all but 1 of 96.
- **Round 3's high numbers have a price.** When a harmless deploy shares words with the error, round 3 blames it in 47 of 48, 17 of them sure. Round 3b and round 4: 0 of 48. Main 26 of 48.
- **Titles count for less now.** With a vague or misleading title and a recorded value, round 4 names the guilty change in 20 of 64. Round 3b 0, main 12.
- **A harmless change that sounds able to do it** is still blamed in 19 of 24 when the logs give another reason, always LOW.

## What round 4 claims

| Claim | Verdict | What I saw |
|---|---|---|
| An extra readings file no longer derails it | **Confirmed** | 15 of 30 right with it and without it. Round 3b fell from 15 to 2, main has 2 either way |
| A broken or empty file no longer ends the run | **Confirmed** | Very deep nesting, 30,000 columns, an empty change list: all answered. 24 attacks held, planted orders followed in 0 of 30 |
| With only an alert and a map it names nothing | **Disproved** | Still names a service in 8 of 8, LOW |
| F1: a repair after the outage isn't blamed | **Disproved for most repairs** | Still blamed in 8 of 16, nearly always LOW. It knows repairs by certain words, such as "fix". Many titles say what was done instead |
| F2: a harmless change beside a guilty upgrade | **Confirmed** | 0 of 16 blamed. The upgrade isn't named, as it says |
| F3: doubt about the ledger never closes a real fault | **Confirmed, with a new crash** | See below |
| F4: an edit recorded late isn't ruled out | **Disproved** | Right in 1 of 9 when the data had grown, something else at MEDIUM in 8 |
| F5: a longer name isn't taken for a copy | **Confirmed** | Healthy namesake blamed 0 of 16. The faulty one still isn't found |
| Late edits are never certain | **Confirmed for one of two kinds** | One kind went from HIGH to LOW. The other is still sure and wrong, 2 of 2 at HIGH |

F6 and F7 weren't tested apart.

- **Its own tests:** 807 of 807 pass. They don't catch the crash.
- **Its own fresh test** reports 1,006 of 1,173 right and none sure and wrong. On my cases, 184 of 389 are fully right and 19 are sure and wrong. The builder's cases are easier for it than strange ones.

## The new crash

**When a log line says that the ledger is unfinished and Secant agrees, it stops with an error and gives no answer.** 15 of 24 such days. No other version does this. It never happened in my other 1,900 runs of round 4.

A better answer: the doubt is written into the answer, and the answer is still given.

**The gain behind it is real.** On 72 days with a wrong report, round 3b said "no active incident" on 50. Round 4 says it on none. It then blames a job, mostly at LOW, and mostly the wrong one.

## The wider exam

| Measure | Main | Round 3b | Round 4 |
|---|--:|--:|--:|
| 60 outages of 15 newer kinds: fully right | 2 | 19 | **23** |
| Right place only | 0 | 18 | 14 |
| Evidence at 100, 50, 25, 10 percent: right of 30 | 2, 2, 2, 7 | 15, 15, 11, 8 | 15, 13, 9, 7 |
| Damaged files: right of 30 | 1 | 14 | 15 |
| "Not enough evidence" is the answer, of 40 | 0, 16 crashes | 16, 16 crashes | **31, no crash** |
| Wrong numbers on thin data, and report 7's faults | same | same | same on all 432 cases |

So "all is well" for two faults that hide each other, and for a ledger from the same wrong data, is still there: 16 of 16. The builder says so too.

## What each weakness costs, on the 389 cases

| Weakness | Main | Round 3 | Round 4 |
|---|--:|--:|--:|
| Outage caused by a change on the list | 9.2 | 12.7 | 13.1 |
| Outage with another cause | 11.4 | 9.1 | 8.8 |
| Healthy system, faulty monitor or faulty ledger not seen as such | 7.5 | 6.5 | 8.4 |
| Two outages at once | 5.2 | 5.2 | 5.2 |
| Wrong numbers with another cause | 4.5 | 4.0 | 3.4 |
| Several data causes on one day | 2.2 | 2.2 | 2.2 |
| Ledger or records missing | 1.4 | 1.4 | 1.4 |
| False comfort, or nothing to compare with | 2.0 | 1.2 | 1.2 |
| Too sure on a thin history | 1.1 | 1.0 | 1.1 |
| A step that can't be rerun | 1.1 | 0 | 0 |

**Quickest marks to win:** on a healthy system round 4 names nothing, which is right, but never says that the system looks healthy. If that counted, it would get 58.

## Would I merge it? Not this zip, but yes once the crash is gone

- **For:** it survives messy folders, never blamed a harmless deploy near the outage, and finds far more unfamiliar outages than main.
- **Against:** the crash. The grade alone doesn't prove a gain over main.
- The next zip should have the crash repaired and nothing else worse. I'll mark it before the deadline.

## What to fix first

1. The crash on an unfinished ledger.
2. "All is well" for faults that hide each other, and for a ledger from the same data.
3. The guilty deploy, still held back in 18 of 40.
4. Repairs whose title doesn't say "fix".
5. A name on nothing but an alert.

## Limits

- 36 of the 72 wrong-report days, and all thin-data cases for wrong numbers, are ones round 3b had met in my exam. The builder never saw them.
- The published outages are the 22 from report 6. No version's answers on them differ.
- The hackathon's own test data is unknown to me, so no grade here predicts the jury's.

## Waiting for Priya

Nothing from the examiner.

## Which version is safest for the Level 2 deadline?

**Round 4 with the crash repaired, and as it stands today still round 4:** it stops with an error in one situation, while main, round 3 and round 3b are derailed by one extra readings file or stopped by an empty change list, and round 3 also blames harmless deploys with certainty.
