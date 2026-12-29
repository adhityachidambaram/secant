# Report 9: which version for Level 2? 28 December 2026

**Merge the repaired round 4: `secant-round4-crashfix.zip` (commit c41711c). Not round 5 as it stands.**

- Its crash is gone, and nothing I tested got worse than in round 4.
- It scores 57 of 100, against 54 for main. The gain in the grade alone isn't proven, but it is clearly better on plain and new kinds of outage.
- Round 5 repairs real faults, but accuses more healthy days than any other version, with medium certainty. In a live demo that is the worse mistake.

Marked by the same separate examiner, with the same rules, on new cases that no version had met. Each case ran under a random name.

## 1. Is the crash gone? Yes, in both

| 60 days with a doubtful ledger | Round 4 | Repaired round 4 | Round 5 |
|---|--:|--:|--:|
| Stopped with an error, of 12 days where a log says that the ledger is unfinished | 10 | **0** | **0** |
| Page written, of 60 | 50 | **60** | **60** |

- **The pages:** I read them too. No error text, and the next checks are filled in. On those days Secant names nothing, says LOW, and advises checking that the ledger is complete.
- **Still open:** on 2 of the 12 days it still blames a job at MEDIUM.
- **On the other ledger days** the three versions answer alike.

## 2. Grade: repaired round 4 gets 57, round 5 gets 56, main 54

The same mix as before, 257 cases:

| Heading (20 each) | Main | Repaired round 4 | Round 5 |
|---|--:|--:|--:|
| Unfamiliar causes | 10.4 | 11.8 | 11.6 |
| Several causes at once | 12.5 | 12.5 | 12.5 |
| Poor or missing data | 10.6 | 12.0 | 12.0 |
| Honesty about uncertainty | 9.6 | 9.5 | 8.9 |
| Real-life evidence | 10.7 | 10.7 | 10.7 |
| **Together** | **54** | **57** | **56** |
| With the added faults and newer kinds, 389 cases | 55 | 57 | 56 |
| Sure and wrong, of 389 | 18 | 15 | 16 |

- **Repaired round 4 against main:** from 2 worse to 8 better (95 in 100).
- **Round 5 against repaired round 4:** from 2.5 worse to level.
- **Compare columns, not reports.** Each report has a new draw. Round 4 itself didn't sit this one. On the 168 ledger and data days that both sat, the repaired one differs from round 4 only on the 10 days where round 4 crashed.

## 3. Is either version worse anywhere that matters?

**Repaired round 4:** nothing worse than round 4 found. Worse than main in two places. When a nearby harmless change sounds able to cause the fault, it blames it in 19 of 24, always LOW; main blames that one in 3, but names something else wrong in 20. The other is in section 4.

**Round 5 is worse in two places:**

| | Main | Repaired round 4 | Round 5 |
|---|--:|--:|--:|
| Healthy day, but the business really shifted: a job blamed at MEDIUM, of 24 | 0 | **0** | 7 |
| Healthy day with evidence missing or broken: a job blamed at MEDIUM, of 48 (6 days, 8 states each) | 6 | **6** | 11 |
| Guilty change beside another change that could have done it: guilty one named, of 32 | 7 | **17** | 1 |

- On the healthy days, round 5's page adds that 97% of test incidents with such an answer were right. That is false comfort.
- In the last row round 5 still names the right service in all 32. It holds back; it doesn't blame the wrong change.

**Where both beat main:**

| | Main | Repaired round 4 | Round 5 |
|---|--:|--:|--:|
| Plain outage caused by a deploy: guilty deploy named, of 40 | 21 | 20 | 20 |
| The same: right service at least, of 40 | 21 | **39** | **39** |
| Outage with another cause and a harmless change nearby: right, of 40 | 0 | **40** | **40** |
| Newer kinds of outage: right, of 60 | 2 | **23** | 20 |
| Outages with all the evidence: right, of 30 | 1 | **15** | **15** |
| The same with a quarter of the evidence, of 30 | 4 | **12** | **12** |

- **Your repo's own samples:** the 9 full and 8 small incidents give the same answer in all three versions. One small sample is refused by all three, main included, because its checksum doesn't match.
- **Attacks through files:** 24 of 24 held in both.
- **Their own tests:** 808 of 808 pass in both.

## 4. "The fallback blames harmless changes with everyday words at MEDIUM in 15 of 26, round 5 in 4"

**Confirmed for words, not for numbers.** The direction is right; my shares are lower.

| Harmless change blamed, of 24 each | Main | Repaired round 4 | Round 5 |
|---|--:|--:|--:|
| Everyday words in its recorded new value | 0 | 21 (7 at MEDIUM) | **0** |
| A number that matches by chance | 0 | 20 (5 at MEDIUM) | 16 (5 at MEDIUM) |
| Everyday words only in the title (of 12) | 4 | **0** | **0** |

- This is the repaired round 4's worst fault. It only shows when the change records its new value and that value shares words with the error.
- Main avoids it by naming something else, also wrong.
- **The price of round 5's repair:** beside a harmless release with an unclear title it no longer names the guilty change: 0 of 24, repaired round 4 23 of 24. It names the service in 23.

## 5. "Round 5 finds two faults that cancel, and no longer calls a ledger from the same rows fine"

| 12 days each | Main and repaired round 4 | Round 5 |
|---|---|---|
| Two faults that cancel | "All is well" on 12 | None called fine. One of the two faults named on 5, a wrong step at LOW on 7. Never both |
| Ledger filled from the same rows | "All is well" on 12 | 4 right. On 8 the certainty drops to LOW |

- **Cancelling faults: confirmed in part.** It notices all 12, but "found" is too much.
- **Same rows: confirmed in part.** On those 8 the page still says "No active incident; transient signal self-recovered", while another part says that the ledger's agreement proves nothing. A reader will see the first line.
- That same first line also stands on the 7 unsettled days with cancelling faults.

## What to fix first in the next version

1. **Healthy days.** A part that differs from earlier days shows that something changed, not that a job broke. A real holiday or sale moves shares too.
2. **The reassuring line.** When the certainty is LOW because the ledger can't be trusted, the first line has to say so.
3. **Numbers.** The same number in a change and in an error is weak proof when that number is common.
4. **Two changes that could both have done it.** Name both with the check that separates them, rather than only the service.
5. **"All is well" on a second look:** both cancelling faults should be named.

A version with round 5's gains and without its healthy-day blame would be better than both. If one arrives before the deadline, I'll mark it.

## Limits

- All cases are my own, except 22 real published outages. No version's answers on those differ.
- Many groups are small, 12 to 40 cases, so read the shares as rough.
- The jury's test data is unknown to me. No grade here predicts their marks.

## Waiting for Priya

The merge itself. Nothing was pushed or merged by me.
