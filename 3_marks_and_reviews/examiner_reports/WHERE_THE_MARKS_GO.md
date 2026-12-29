# Where the marks go: round 7, graded mix, 28 December 2026

**Almost all of the 46 missing marks can be won.** On this exam the highest honest mark is about 97 to 99 of 100. Only 0.3 marks can't be earned at all, and 3.4 more only as a best lead that no evidence proves.

That says the exam is solvable, not that Secant is close. Round 7 has 54.4, and the marks are spread over eleven weaknesses, none worth more than 7.4.

Written by kind of weakness, never by case. The rules and the strictness are unchanged.

## By heading

| Heading (20 each) | Got | Lost |
|---|--:|--:|
| Unfamiliar causes | 11.6 | 8.4 |
| Several causes at once | 13.2 | 6.8 |
| Poor or missing data | 10.9 | 9.1 |
| Honesty about uncertainty | 8.0 | 12.0 |
| Real-life evidence (published outages) | 10.7 | 9.3 |
| **Together** | **54.4** | **45.6** |

Of the 12.0 under honesty, 8.1 go on healthy systems and days that Secant doesn't call healthy, and 3.8 on answers that were sure but wrong or half right.

## By weakness

"Second draw" is round 6 on the exam of report 10. The order of the big ones holds, so this isn't luck of one draw.

| | Weakness | Marks lost | Second draw |
|---|---|--:|--:|
| 1 | **The evidence names the culprit, Secant names the sufferer.** A line says which job, client or outside party uses up a shared resource. The answer stays with the part that is short of it | 7.3 | 7.1 |
| 2 | **Two outages at once, one named.** The second part is not in the answer | 5.5 | 5.6 |
| 3 | **The part below spoke first.** Something that others rely on reports its own trouble, and the answer names a caller | 5.4 | 5.1 |
| 4 | **The guilty change was made on another part** than the one that fails, such as a shared helper, a supplier of data or an access list | 4.5 | 4.5 |
| 5 | **The ledger is wrong, the report is right.** The ledger's own notes say so, and Secant blames a job, sure | 4.4 | 4.1 |
| 6 | **Healthy, and not said.** Secant names nothing, or says "not settled" | 4.1 | 4.9 |
| 7 | **The guilty change was made on the failing part itself** but isn't tied to what its lines and readings show | 4.0 | 3.3 |
| 8 | **Only the monitoring is broken.** The services are fine, the measuring isn't | 3.2 | 3.2 |
| 9 | **One step after the source.** The answer names the step where the damage shows, not the input that brought it | 2.8 | 2.4 |
| 10 | **An edit not tied to the wrong number**, mostly with thin history or no ledger | 2.7 | 3.4 |
| 11 | **Several data faults on one day**, not all named | 1.9 | 1.9 |
| | **Together** | **45.6** | **45.5** |

- **Outages cost 30 of the 46 marks** (rows 1 to 4, 7 and 8), wrong numbers and healthy days the rest.
- **Evidence taken away explains little.** Cases with missing logs, readings, records or history cost 10 marks. The other 36 are lost with all the evidence on the table.
- **Published outages are the hardest group:** 9.3 marks, nearly all in weaknesses 1 and 3. They have a few lines of text and no readings, so the answer must come from reading what the lines say about each other.

## What can't be earned

For every kind of lost case I asked: could a careful expert with only this folder name the cause?

| | Marks | Why |
|---|--:|---|
| **Yes, the evidence says it** | 41.9 | A line, a change, a reading or the rows themselves point to it, and the others are excluded |
| **Only as the best lead** | 3.4 | The part's own lines and readings are gone, or the link is never written down. The timing and the change fit, but nothing proves it. Naming it at LOW earns the mark, naming it as sure would not be honest |
| **No** | 0.3 | Without a ledger nothing shows that the number is wrong |

- **Highest honest mark:** 99.7 if every best lead turned out right, about 98 if half did. I'd say 97 to 99.
- **How I checked:** I read the evidence in at least one case of nearly every kind of outage, and for wrong numbers how each kind was built. I didn't go through all the lost cases line by line.
- **My judgement has a bias:** I built the cases and know the answers, so some may look plainer to me than they are. Nobody has solved them blind. Take the ceiling as an upper end.
- **It is the ceiling of this exam, not of real life.** My cases always leave a trace of the cause. The published outages were written down by people who already knew it. Raw evidence from a live outage is messier.

## What this means for the work

1. **Read who does what to whom.** Weaknesses 1, 3 and 4 are one skill and cost 17 marks: a line often names two parties, and the one that takes, refuses or stopped answering is the cause, not the one that complains.
2. **Keep looking after the first answer.** When one cause is found, ask what stays unexplained. In all 8 double outages the second part's own readings rise many times over while its neighbours' reasons don't cover it. Worth 5.5, and 1.9 more for data.
3. **Doubt the measuring stick.** Weaknesses 5 and 8 cost 7.5: ask whether the ledger or the monitoring itself is at fault before blaming what it measures.
4. **Say "healthy" when it is.** 4.1 marks. Nothing slower, nothing failing and an independent agreement is an answer. "Not settled" needs a sign of a fault.
5. **Go back to the input.** 2.8 marks: a step whose own query is unchanged didn't create the damage.

Winning half of what can be won would bring round 7 to about 77.

## How far to trust these figures

- **Few cases carry much weight.** The mix has 257 cases, but the 8 double outages carry 10 marks and the 16 healthy or faulty-monitor cases carry another 10. One healthy day is worth 0.6 marks or more.
- **From the next version on** I'll draw more cases for these two groups, with the same rules and the same weight for each heading. The grade will swing less. It won't get easier.
- **A fix for one weakness can cost another.** Rounds 5 and 7 both showed that, so the sums above are not a promise.
- Weaknesses are sorted by what the answer got wrong. A few cases would fit two rows. Each is counted once.
