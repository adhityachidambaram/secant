# What each weakness costs, from 60 to 100

Measured on round 1 (grade 60.1, so 39.9 marks are missing). Main loses the same marks. The marking rules stay as they are.

| # | Weakness | Marks it costs |
|--:|---|--:|
| 1 | Outages with a deploy list: the cause isn't found | 22.7 |
| 2 | Two outages at once: only one is named | 5.2 |
| 3 | The ledger is never doubted (2.4 of it through honesty) | 3.6 |
| 4 | A busy, healthy system is accused (mostly through honesty) | 2.5 |
| 5 | Too sure on a thin history | 2.0 |
| 6 | Several data causes on one day, not all named | 1.6 |
| 7 | Data faults found only with a ledger or records at hand | 1.2 |
| 8 | Stops one step after the true source | 0.8 |
| 9 | Single misses on data | 0.2 |

- Numbers 1, 2 and 4 are the same outage half of Secant: together **30 of the 40 missing marks**.
- **Inside number 1**, 9.4 marks are lost where the cause is not in the deploy list at all, and 13.2 where it is. So searching the place first is needed, and so is choosing the right change afterwards.
- On fresh seeds the order is nearly the same: 23.0 and 5.2 for the first two.

## Two serious flaws cost nothing in this grade, and that is a gap in my exam
- "All is well" when nothing could be compared, and a step that can't be replayed clearing the guilty change, were tested apart from the marked sets.
- From report 3 on they are part of the exam, for main as well, so that the versions stay comparable. This makes the exam harder, not easier.

## Are any lost marks unfair?
- **At most 0.6 of the 39.9.** In one incident the failing service's own records are gone, and what remains points to the cause without proving it. Naming it as an unsure lead is possible and is what I mark as right.
- Everywhere else the evidence settles the answer. Where it can't, "can't tell" is the right answer and gets full marks.

## What 100 would mean
- Full marks on hidden incidents of my making, plus a set of published ones. It would not mean that Secant is right in every real outage.
- With sets of this size, 100 once can be luck. Two fresh exams in a row are the fair test.
