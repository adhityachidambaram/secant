# Secant: everything done up to 29 December 2026, 7:20 AM

This replaces every earlier zip. All of their work is in here too.

## Which version to use

- **The newest code is in `1_code_to_use/secant/`.** It is round 10c: the team's main on GitHub (600cdb97), the updated README, and 40 engine fixes.
- **Wait with pushing it until the examiner has marked it.** Its last checks were still running when this zip was packed. You get the answer in the chat.
- **Don't push rounds 9, 10, 11 or 12.** Round 9 can blame a busy service that has nothing to do with the outage. Round 10 calls a day fine when its rows were loaded twice. Rounds 11 and 12 score lower on real outages.
- Nothing in `frontend/` or `web/` is changed.

## The marks

| Who marked | What | Mark out of 100 |
|---|---|--:|
| Separate examiner, hidden cases | Old main (f62ff8f) | 52.3 |
| | Main now | 61.5 |
| | Rounds 7, 8 and 9 | 61.5 each |
| | Round 10 | 68.5 |
| | Round 11 | 65.3 |
| | Round 12 | stopped early: lower than round 10 on real outages |
| | Round 10c | being marked |
| Same examiner, second sealed exam | Main now | 61.8 |
| | Round 10 | 69.2 |
| ChatGPT | Round 10, usual question | 61 |
| | Round 10, as strict as possible | 52 |
| Gemini | Round 10, usual question | 85 |
| | Round 10, as strict as possible | 51 |

- The goal of 100 is not reached.
- ChatGPT and Gemini only read text. They ran nothing.
- Neither of the examiner's exams has a day whose rows were loaded twice, so round 10's marks don't show that fault.

## What got better in round 10 and 10c

- Replays say honestly when they are only an estimate. This gave almost all of the extra marks.
- Two faults that hide each other: 14 of 72 such days are wrongly called fine. On main it is 46.
- 10c repairs the day whose rows were loaded twice, and a headline that said "No active incident" when nothing was settled.

## Still open

- Real outages score the same as on main. Ten new fixes for them are in `4_fixes_and_fault_lists/overdrive/patches/`. They scored lower in the hidden exam, so they are left out.
- Unusual healthy days are called healthy less often than on main: 31 of 96 against 52, measured on round 10.
- A day loaded twice with every amount slightly changed can still be called fine: 9 of 24.
- ChatGPT and Gemini wrote 53 hard cases as hostile judges. Round 10c gets 8 right. Wide tables of readings, written reports, Excel, Word and PDF are the main reasons.
- An alert file without its "kind" stops the investigation.
- Some secrets aren't masked yet, so don't feed it real logs that hold keys.

## What is in each folder

| Folder | What it holds |
|---|---|
| `1_code_to_use/secant/` | The complete code of round 10c, without git history |
| `2_all_versions/` | Every version from round 6 on. HOW_TO.md there says how to open one |
| `3_marks_and_reviews/` | The examiner's reports and scorecard, all ChatGPT and Gemini reviews, their hard cases, and where the points were lost |
| `4_fixes_and_fault_lists/` | The fault lists, the scripts that show each fault, the failure lab, and every fix as its own patch |
| `5_training/` | Training rounds 1 to 3: scripts, results and why real outages are missed |
| `6_platform_notes/` | Notes, pictures and layouts of the platform |
| `7_older_work/` | Level 1 files, dossiers, early notes, unfinished Level 2 changes, and the START_HERE of 28 December |

## Left out

- The examiner's hidden cases, so that the exam stays fair.
- One very large patch of round 8. The same version is in `2_all_versions/secant-versions.bundle`.
- Rounds 1 to 5, earlier platform zips, the demo video folder, the largest training recordings and three candidate network zips.
