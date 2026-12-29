# Secant: everything done up to 28 December 2026, 3:25 PM

Work stopped then, on Priya's word. This pack was put together the same evening. **Nothing here is merged or pushed.**

## Which version to use

- **Use round 6.** It is ready in `1_code_to_use/secant/`, already joined with the five dashboards.
- **It is built on** the team's main, commit f62ff8f (still the newest main on 28 December, evening).
- **Tested together:** 941 Python tests pass, 1 is skipped. The page tests were run earlier on the platform alone (63 pass), not again on this joined copy.
- **Don't use round 7:** it drops a readings file when a service's name holds a word like "job".
- **Don't use round 8 yet:** its 819 tests pass on a fresh copy, but its last check was cut off and nobody has marked it.

## The marks so far

| Who marked | What | Mark out of 100 |
|---|---|--:|
| Separate examiner, hidden cases | Team's main | 55 |
| | Round 6 | 55 to 58 (54 in the next exam) |
| | Round 7 | 54 |
| Separate examiner, new and harder exam | Team's main | 52.3 |
| | Rounds 6, 7 and 8 | not marked |
| ChatGPT, asked twice | Round 7 | 58 and 62 |
| Gemini, asked twice | Round 7 | 75 and 77 |

- The goal of 100 is **not** reached.
- ChatGPT and Gemini only read text. They ran nothing.

## Serious faults still open

These were shown on round 7 with made-up cases. Round 6 is older and hasn't been tried on them, so expect them there too.

1. **A wrong report closed as fine.** When the report comes as a CSV table, Secant can read its input table instead (12 of 12).
2. **Two faulty edits side by side in one query.** Only the first is named, and the other is cleared (6 of 6).
3. **Five or more faults at once.** All of them were found in 0 of 144 cases.
4. **A step without a stored query** hides the guilty change, and an innocent job is named (16 of 16).
5. **A ledger kept in cents** gets an innocent job blamed (16 of 16).
6. **It can hang** on a text with about 40 lines that start with `--`.
7. **Some secrets aren't masked,** such as GitLab tokens and Slack webhooks. Don't feed it real logs that hold such keys.

Two faults that hide each other are closed as fine in rounds 6 and 7. Round 8 has a fix for that, not yet marked.

Full lists: `4_faults_and_started_fixes/overdrive/register/auditor.md` and `.../wrapup/auditor/NEW_FAULTS.md`.

## What is in each folder

| Folder | What it holds |
|---|---|
| `1_code_to_use/secant/` | The complete code of round 6 with the five dashboards |
| `2_all_versions/` | Rounds 6, 7 and 8 and the joined version as git branches, and small code-only patches. See HOW_TO.md there |
| `3_marks_and_reviews/` | The examiner's 11 reports, the new exam's rules and first scorecard, all ChatGPT and Gemini reviews, and where the points were lost |
| `4_faults_and_started_fixes/` | The fault lists, the scripts that show each fault, the failure lab, and every started fix |
| `5_training/` | Training rounds 1 to 3: scripts, results and why real outages are missed |
| `6_platform_notes/` | Notes, pictures and layouts of the platform |
| `7_older_work/` | Level 1 files, dossiers, early notes and unfinished Level 2 changes |

## Started and not finished

- **Fixes for the open faults:** none is written yet, apart from round 8's.
- **Dependency map:** works and is in every answer, but isn't used to decide the cause.
- **Calibrated confidence:** the code is there, the table was never fitted.
- **Failure lab:** makes 467 cases. Secant hasn't run on that set, only on 118 try-out cases.
- **Training:** no neural network was good enough to go in. Signs learned from real systems found 90 of 356 real outages, against 69 for round 7. No unseen test has checked the repaired version. A later change cuts false alarms on one system from 29 to 2 of 41, but costs 3 outages on another.
- **Comparing six kinds of model:** the scripts are written, but there is no winner.
- **The 14 reports of the overdrive brief:** three exist in part (the six gaps, the outside AI review and the scorecard). The rest were not written.

The STATE.md files in `4_faults_and_started_fixes/overdrive/wrapup/` say exactly where each part stands.

## Left out to keep the zip small

- Older zips that a later one replaces (rounds 1 to 5, earlier platform zips, test packs).
- The separate demo video folder, large training recordings, and three candidate network zips that didn't make it in.
- The breaking kit's test recordings aren't in `1_code_to_use`, but they are in the git file in `2_all_versions`.
- The examiner's hidden cases, so that the exam stays fair.
