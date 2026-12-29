# Independent AI review of Secant

State: 28 December 2026, 15:20 IST. Covers rounds 3b to 7. Round 8 and tonight's final version are **not reviewed yet**; their sections are added when they exist.

## Who answered, and how
- **ChatGPT:** gpt-6-luna. **Gemini:** gemini-3.5-flash-lite. Both small, fast models, reached through Priya's own Make account. No other outside model was asked.
- Each got the same text at about the same time, never the other's answer, and no earlier mark.
- They read text only: public files, the unmerged changes, tests and results. They ran nothing. No secrets, personal details, hidden exam cases or production data were sent; each text was scanned first.
- Their word isn't proof. Every point was checked by the review desk, mostly by running the version's own code. The hidden exam stays the judge.
- Cost so far: 432.13 of this month's 1,000 Make credits, public rounds included.

## What was asked and what came of it
| Version | Asked | Points | True | Wrong | Other |
|---|---|---|---|---|---|
| Round 3b (2e70cb9) | full audit | 53 | 28 | 19 | 6 can't tell |
| Rounds 4, 5 | not sent; the desk's own tests only | | | | |
| Round 6 (5892c40) | everything new since 3b | 59 | 31 | 25 | 3 can't tell |
| Round 7 (a7b515a) | what is new since round 6 | 9 | 2 | 6 | 1 by design |
| Round 7 (a7b515a) | the design: maths, sureness, missing cases, better ways | 29 | 17 | 9 | 2 can't tell, 1 by design |
| Together | | 150 | 78 | 59 | 13 |

ChatGPT was right in 54 of 63 points, Gemini in 24 of 87. Gemini's "critical" labels were mostly wrong; a few of its smaller points still helped, such as the measure that was always zero.

## The marks out of 100
| Version | ChatGPT, asked twice | Gemini, asked twice |
|---|---|---|
| Round 7 (a7b515a) | 58, 62 | 75, 77 |
| Round 8 | not marked yet | not marked yet |
| Final version | not marked yet | not marked yet |

Costliest reasons: the proof is the team's own (5.5 points on average), weak results on real systems (4), two faults that hide each other (3.5), public pages about an older version (3.5), missing data (3.25). All checked reasons: secant-reviews/POINTS_LOST.md.

## What turned out true in the design (round 7)
1. **High:** two faults that only act together are both cleared, and an innocent change can be blamed in their place.
2. **High:** more than three faults can't be found, and the answer can still say "restored".
3. **High:** faults whose effects don't add up are lost when many innocent changes surround them.
4. **Medium:** a chance fit is taken for proof if the true cause isn't listed. In 192 whole runs an innocent change was then named 35 times, always at LOW.
5. **Medium:** a measure that was always zero jumps to the top; ratios of different measures are compared; a caller's processor use can take the blame.
6. **Medium:** a query that draws a sample counts as repeatable; more memory and less memory both "cause" a memory error; the search takes 27 seconds at 150 suspects.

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
- Round 8: review, marks, and which of the points above it settles.
- The final version: review and marks by 23:00.
