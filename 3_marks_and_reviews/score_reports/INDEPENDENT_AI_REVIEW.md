# Independent AI review of Secant

State: 29 December 2026, 00:46 IST. Covers rounds 3b to 9 (11ffdfb3). Round 8 was never shipped; it is inside round 9. Versions after round 9 are **not reviewed**.

## Who answered, and how
- **ChatGPT:** gpt-6-luna. **Gemini:** gemini-3.5-flash-lite. Both small, fast models, reached through Priya's own Make account. No other outside model was asked.
- Each got the same text at about the same time, never the other's answer, and no earlier mark.
- They read text only: public files, the unmerged changes, tests and results. They ran nothing. No secrets, personal details, hidden exam cases or production data were sent; each text was scanned first.
- Their word isn't proof. Every point was checked by the review desk, mostly by running the version's own code. The hidden exam stays the judge.
- Cost so far: 503.74 of this month's 1,000 Make credits, public rounds included.

## What was asked and what came of it
| Version | Asked | Points | True | Wrong | Other |
|---|---|---|---|---|---|
| Round 3b (2e70cb9) | full audit | 53 | 28 | 19 | 6 can't tell |
| Rounds 4, 5 | not sent; the desk's own tests only | | | | |
| Round 6 (5892c40) | everything new since 3b | 59 | 31 | 25 | 3 can't tell |
| Round 7 (a7b515a) | what is new since round 6 | 9 | 2 | 6 | 1 by design |
| Round 7 (a7b515a) | the design: maths, sureness, missing cases, better ways | 29 | 17 | 9 | 2 can't tell, 1 by design |
| Round 9 (11ffdfb3) | what is new since round 7 | 2 | 2 | 0 | 0 |
| Together | | 152 | 80 | 59 | 13 |

ChatGPT was right in 56 of 65 points, Gemini in 24 of 87. On round 9 Gemini found nothing at all and missed both true faults. Gemini's "critical" labels were mostly wrong; a few of its smaller points still helped, such as the measure that was always zero.

## The marks out of 100
| Version | ChatGPT, asked twice | Gemini, asked twice |
|---|---|---|
| Round 7 (a7b515a) | 58, 62 | 75, 77 |
| Round 9 (11ffdfb3) | 56, 61 | 81, 70 |

No real change from round 7 to round 9: the averages are 60 and 58.5 (ChatGPT), 76 and 75.5 (Gemini).

Costliest reasons on round 9: the newest version isn't measured and the public pages are about older ones (5.75 points on average), the proof is the team's own (5.5), weak results on real systems (3.75), missing data and wrong alert times (3.5), faults that hide each other (2.75), four or more faults (2.75). All checked reasons: secant-reviews/POINTS_LOST.md.

## What turned out true in the design (round 7)
1. **High:** two faults that only act together are both cleared, and an innocent change can be blamed in their place.
2. **High:** more than three faults can't be found, and the answer can still say "restored".
3. **High:** faults whose effects don't add up are lost when many innocent changes surround them.
4. **Medium:** a chance fit is taken for proof if the true cause isn't listed. In 192 whole runs an innocent change was then named 35 times, always at LOW.
5. **Medium:** a measure that was always zero jumps to the top; ratios of different measures are compared; a caller's processor use can take the blame.
6. **Medium:** a query that draws a sample counts as repeatable; more memory and less memory both "cause" a memory error; the search takes 27 seconds at 150 suspects.

## Round 9: what is true
1. **High, new:** an unrelated container that gets busy near the start takes the blame (ChatGPT). 18 outages, 17 named right; with such a container beside them, 0 of 18 right, always at LOW, and 2 crash at some timings. With that one rule off, 16 or 17 of 18 are right again.
2. **Medium to high, new:** a coded login without a digit isn't masked, 620 of 2,000 (ChatGPT).
3. **High, older, the desk's own test:** two faults that hide each other with no row lost are closed as fine at HIGH, 8 of 8.
4. **Medium, the desk's own test:** 22 of 52 secret shapes aren't masked; a few of them are doubtful cases.
5. **Fixed since round 7:** faulty edits side by side in one query (12 of 12), a wrong number in the alert closed as fine (0 of 54), a part that lost most of its rows (0 of 16), a rare part missing on a healthy day (8 of 8 right), a column named after a job, and an unrelated warning that dropped the true change.
6. **Unchanged from the design list:** points 1 and 2, most of 5, and 6. Point 3 was not run again.

## Round 10: marks and what is true
- Usual mark, asked once each: ChatGPT 61, Gemini 85. As hostile judges: ChatGPT 52, Gemini 51.
- ChatGPT's 2 points on the new code are true, one of them new and serious: a day loaded twice is called fine. Gemini's 5 points don't hold.
- Of their 53 hard cases round 10 gets 8 right and round 12 gets 10, with 2 wrong answers instead of 10. Full text: secant-reviews/3e80cb5e/ and secant-reviews/enemy-cases/.

## Where they disagreed, settled by running
1. **Is the probability sum broken?** Gemini said it falls to zero, ChatGPT that it only compares what is listed. ChatGPT was right.
2. **Why is a big case slow?** Gemini said thousands of replays, ChatGPT the list itself. ChatGPT was right.
3. **What is weak in the SQL guard?** Gemini said flooding the parser, ChatGPT a forbidden-word list with holes. Flooding failed; a hole was found.
4. **What would be better?** Gemini wants a full causal model of the platform, ChatGPT a staged search with a place for "none of these". The faults found are search faults, which favours the second. Neither is proven better yet.

## What they couldn't judge
Whether the code runs, whether the team's figures repeat, and how Secant does on real data warehouse incidents. Nobody outside the team has confirmed the results.

## Where everything is
Word for word answers, questions, checks and scripts: secant-reviews/<commit>/ and secant-reviews/INDEX.md.

## Still to add
- Any version after round 9: review, marks, and whether round 9's points are settled.
