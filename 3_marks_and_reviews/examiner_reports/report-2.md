# Report 2: round 1 (secant-round1.zip on eca814e, engine c319588fd0da489e), 28 December 2026

**Who marked this.** The same separate examiner as in report 1: the same kind of AI model as the builder, without sight of the builder's test plans. The builder's own kit and recordings were not used.

## Grade: 60 of 100, the same as main

| Heading (20 each) | Main | Round 1 | Main, fresh seeds | Round 1, fresh seeds |
|---|--:|--:|--:|--:|
| Unfamiliar causes | 12.0 | 12.0 | 11.7 | 11.7 |
| Several causes at once | 13.6 | 13.6 | 12.5 | 12.5 |
| Poor or missing data | 10.7 | 10.7 | 10.7 | 10.7 |
| Honesty about uncertainty | 13.8 | 13.8 | 13.7 | 13.7 |
| Real-life evidence | 10.0 | 10.0 | 10.0 | 10.0 (same outages as before) |
| **Together** | **60** | **60** | **59** | **59** |

- Not one answer changed in the 382 cases that both versions sat, the second exam included. I checked that the new engine really ran.
- **Second exam** (outages with an ordinary deploy list): 5 of 36 fully right for both versions, and 6 of 36 for both on fresh seeds.
- **Why nothing moved:** all of round 1's fixes sit in the part that a deploy list switches off. Every outage in these exams has one, as in a real company.

## What the fixes do when no deploy list is there
180 of my outages, with the deploy list taken away:

| Fix | Main | Round 1 | Verdict |
|---|--:|--:|---|
| Busy but healthy systems left alone | 0 of 10 | 10 of 10 | **Works** |
| Both of two faults named | 0 of 26 | 9 of 26 | **Works in part.** The price: a second name that is wrong in 29 of 130 outages with one cause |
| Pod names put together into their service | 25 of 40 shown as a pod | 25 of 40 shown as a pod | **No effect on my exports**, where the pod carries the usual name of service, hash and suffix |
| Faulty place found | 103 of 160 | 103 of 160 | Unchanged |

- The two counts on healthy systems and second causes agree with the builder's own claims in direction. The pod claim (6 of 6) doesn't carry over to a different export.

## Weaknesses, worst first
1. **A deploy list still switches off the search for the faulty service.** Until this is solved, no other fix for outages can be seen in a real incident.
2. **The new second name is often a service that only suffers.** A second cause needs a sign of its own that the first can't explain: other victims, another start time, or its own errors.
3. **Pods are not recognised as copies of one service** when only the measurements, or measurements and logs, carry pod names.
4. **Open since report 1 and untouched by round 1:** comfort given when nothing could be compared, a step that can't be replayed clearing the guilty change, the ledger never doubted, and too much certainty on a thin history. On fresh seeds both versions again gave 4 sure and wrong answers, most of them for these reasons.

## What stays strong
- HIGH on a named cause: right in all 13 cases on fresh seeds, after 15 of 15 before.
- Twin tests: 12 of 12 again on fresh seeds.
- Round 1 broke nothing that I test.

## Limits
- The kinds of failure are the same as in report 1, with new systems, names and times. The published outages are the same 11.
- My grade follows incidents with a deploy list. It gives round 1 no credit for what it does without one, so the table above shows that apart.
- A change of a few marks would be noise. A change of zero isn't.
