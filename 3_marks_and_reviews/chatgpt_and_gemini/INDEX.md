# Outside reviews of unmerged Secant versions

| Version | Builder's commit | On public main | Tree hash | Date (IST) | ChatGPT | Gemini | Findings checked | Critical open | State |
|---|---|---|---|---|---|---|---|---|---|
| Round 3b | 2e70cb9 | eca814e | 6512347 | 28 Dec 2026, 06:27 to 06:36 | done, gpt-6-luna, 2 parts | done, gemini-3.5-flash-lite, 2 parts | yes, 53 points | 1 (F2; F1, F3 and F4 hold on round 4) | answered in 2e70cb9/builder-answer.md, checked on round 4 |
| Round 4 | e4dba7d | eca814e | 53718c9 | 28 Dec 2026, checked from 07:42 | pending, not sent | pending, not sent | my own checks only, 5 findings | R1 in part, see S1 | replaced by round 5; answered in e4dba7d/builder-answer.md |
| Round 5 | 35c16ef | eca814e | fc66829 | 28 Dec 2026, checked from 09:18 | pending, not sent | pending, not sent | my own checks only, 2 new findings | 0 (S1 and S2 hold on round 6) | replaced by round 6; answered in 35c16ef/builder-answer.md |
| Round 6 | 5892c40 | f62ff8f | f0cb5ac | 28 Dec 2026, 11:16 to 11:45 | done, gpt-6-luna, 2 parts | done, gemini-3.5-flash-lite, 2 parts (everything since round 3b) | yes, 59 points | 0 (T2 fixed; what is left of T1 is U1) | answered in 5892c40/builder-answer.md, checked on round 7 |
| Round 7 | a7b515a | f62ff8f | b6dd04b | 28 Dec 2026, 13:19 to 13:32, both asked 14:53 | done, gpt-6-luna, 1 run | done, gemini-3.5-flash-lite, 1 run (what is new since round 6, and strategies) | my own checks: 3 findings; the reviewers' 9 points: 2 true (none critical), 6 wrong, 1 by design | 1 (U1), builder is fixing it in round 8 | hold lifted 28 Dec, 14:47 IST; strategies in a7b515a/strategies.md |
| Round 9 (round 8 never shipped) | 11ffdfb3 | ea9d6e3 | 17ce2ed4 | 29 Dec 2026, 00:25 to 00:46 | done, gpt-6-luna, 1 run | done, gemini-3.5-flash-lite, 1 run, no finding | 2 points, both true; my own checks beside them | 0 critical; high: W1 (new), V1, D1 | findings in 11ffdfb3/findings.md, waiting for builder-answer.md |
| Round 10 | 3e80cb5e | 600cdb97 | see bundle | 29 Dec 2026, 06:38 to 06:55 | done, gpt-6-luna, 1 run | done, gemini-3.5-flash-lite, 1 run (what is new since round 9) | 7 points, 2 true (both ChatGPT); my own checks beside them | 0 critical; high: X1 (new), X2, X3, V1 | X1 to be fixed or switched off before a push |
| Round 10c | d664c129 | 600cdb97 | see bundle | 29 Dec 2026, 07:08 to 07:18 | not asked (15 lines, a fix) | not asked | my own checks: X1 fixed, X3 half fixed, X6 left over | 0 critical; high: X2, V1 (older) | nothing here stops it |

- The next version is sent only when builder-answer.md in the last reviewed folder deals with every critical finding: fixed with a test, or shown by running not to be a fault.
- Builder: put a new version's tests and results in <commit>/from-builder/.
- Make credits: round 3b 66.78, round 6 72.68 (ChatGPT 22.45, Gemini 50.23). Round 7 33.80 (ChatGPT 11.66, Gemini 22.14). Marks for round 7 45.04 (ChatGPT 15.42, Gemini 29.62). Design examination of round 7 50.71 (ChatGPT 17.14, Gemini 33.57). Round 9: marks 47.98 (ChatGPT 16.14, Gemini 31.84), review 23.63 (ChatGPT 9.55, Gemini 14.08). Everything together 503.74 of 1,000 this month; **496.26 left**, reset 8 January 2027. One version costs about 72 (marks 48, review 24).

## Marks out of 100 (same question every time, each asked twice)

| Version | Commit | Date (IST) | ChatGPT | Gemini | Answers |
|---|---|---|---|---|---|
| Round 7 | a7b515a | 28 Dec 2026, 14:58 to 15:00 | 58 and 62 | 75 and 77 | a7b515a/marks-chatgpt.md, a7b515a/marks-gemini.md |
| Round 9 | 11ffdfb3 | 29 Dec 2026, 00:33 to 00:37 | 56 and 61 | 81 and 70 | 11ffdfb3/marks-chatgpt.md, 11ffdfb3/marks-gemini.md |
| Round 10 | 3e80cb5e | 29 Dec 2026, 06:41 | 61 (asked once) | 85 (asked once) | 3e80cb5e/chatgpt.md, 3e80cb5e/gemini.md |

Strict mark, as a hostile judge (another question, not comparable): round 10 ChatGPT 52, Gemini 51.

- Why points were lost, checked and in order: POINTS_LOST.md. The question and how it is made: marks/.
- Not comparable with 76 (ChatGPT) and 84 (Gemini) of 06:10 on public main: that question didn't show weak results and known faults. Opinions, not proof.

## Design examination (Priya's brief of 28 Dec, 15:01, section 9)
- Round 7, a7b515a, 28 Dec 2026, 15:06 IST: both, two parts each, in a7b515a/design-exam/. 29 points: 17 true, 9 wrong, 2 can't tell, 1 by design. 3 high (D1 to D3, repair.py). Faults for their owners: secant-overdrive/register/review-desk.md.

## Enemy cases (Priya's ask of 29 Dec, 01:40)
- 56 cases from both, 53 hold, 19 held back. Round 10b with the outage patches against main, reasons and open cases: enemy-cases/README.md. Credits 95.90 (ChatGPT 35.29, Gemini 60.61). Total now 599.64 of 1,000, 400.36 left; this line replaces older totals above.
- Round 10, 29 Dec, 06:41 to 06:47: 75.85 credits (ChatGPT 24.81, Gemini 51.04). Total now 675.49 of 1,000, 324.51 left; this replaces the totals above. Tonight 171.75 of the 250 allowed.
