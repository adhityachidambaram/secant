# Secant overdrive: who does what until 23:30 IST, 28 December 2026

Priya's brief: message cmsg_01N7Y9u71qLhqK4HhQWf669cBk9NKKzBrqxQtefgqj8Zqk (15:01 IST). Read it whole: it is the source, and this file only splits the work.
Hard deadline 23:30 IST. Times below are IST (UTC+5:30).

## Where things are
- Public repo main: f62ff8f. Newest version to build on: whatever /mnt/project-files/secant-l2/CURRENT.md names. Round 7 (a7b515a) now, round 8 soon.
- Reports go in /mnt/project-files/secant-overdrive/reports/, under the file names in section 14 of the brief.
- Patches for the final version go in /mnt/project-files/secant-overdrive/patches/<gap or topic>/, each with a README: what it fixes, the numbers before and after, the commit it applies to, the tests run.
- The failure lab lives in /mnt/project-files/secant-overdrive/SECANT_FAILURE_LAB/.
- Faults found by anyone: one line each in /mnt/project-files/secant-overdrive/register/<your name>.md (severity, place, how to reproduce, who should fix it). One file per worker, so nobody overwrites another.

## Owners
| Worker | Owns | Code files it may change | Reports |
|---|---|---|---|
| Builder | Gap 5 (hidden dependencies), gap 6 (correlated evidence, confidence), rounds 8 and 9, and putting the final version together | where, paths, said, signs, telemetry, health, court, belief, observe, parts | its parts of 2 and 3 |
| Gap fixer | Gaps 1 to 4 (replay fidelity, interacting faults, many faults at once, metric meaning) | undo, trial, replay, repair, decide, bundle, detect, ingest/ | 2 and 3 (gathers the builder's parts) |
| Failure lab | Test families A to E, the runner. Fixes nothing | none | 4, 5 |
| Auditor | Architecture, security, speed and memory, research and datasets, and gathering the pack. Fixes nothing | none | 1, 6, 10, 12 (speed; the examiner gives calibration), 14 and the pack |
| Network trainer | Neural and hybrid comparison A to F | points and its own files | 7, 8 |
| Examiner | Hidden holdout, the 100-point examination | none | 9, 13, calibration figures for 12 |
| Review desk | ChatGPT and Gemini | none | 11 |

A change needed in someone else's file: write it in the register for its owner, or as a patch, never directly.

## Times
- **17:30** the lab's first run and the auditor's worst faults are in the register. Gaps reproduced.
- **21:15** last patches from the gap fixer and the network trainer. Later ones wait for the next version.
- **22:00** the builder names the final version in CURRENT.md. After this only a fix for a crash or a serious step back goes in.
- **22:45** all reports in, with whatever is finished. **23:00** examiner's marks and the reviewers' marks on the final version, or on the last one marked, saying which.
- **23:15** the pack is ready.

## Rules for everyone
- No push, no merge, nothing in frontend/. No packages beyond Secant's own requirement files. A zip and patches only.
- The examiner's hidden cases stay with the examiner. The lab's "unseen" family (E) stays closed to the builder, the gap fixer and the network trainer until the final run.
- Every fix is judged on cases its maker didn't look at, and on the older cases too. A fix that costs healthy or older cases more than it wins stays out, and is written down as failed.
- Write what really happened. Not finished is "not finished", an estimate is "estimated", and an outside review that didn't happen is never claimed.
- If one thing is stuck, do the next. Save often: a session can be replaced.
- Report to the main chat only at the times above, or when something serious is found. Use the brief's checkpoint headings, in plain words.

## Added 15:25: Priya's limit on usage
Priya wrote at 15:23: "Don't go for extra credits stop when my model limits are over". So the work may stop at any moment before 23:30.
- Most valuable thing first, always. No repeats of a run that already gave its answer, no extra helpers unless they really save work, short reports.
- Save each finished piece in secant-overdrive/ at once, in a state that someone else can use as it stands. Keep a first version of every report from now on, not only at 22:45.
- Builder: keep the best tested version named in CURRENT.md at all times.
- Auditor: keep the pack buildable from now on, with a first one by 19:00.
- Never switch on, buy or ask for extra usage.


## STOPPED Dec 28, 15:25 IST
Priya wrote "Stop everything". The whole overdrive is stopped. No session, routine or timer restarts any part of it until Priya asks.


## STARTED AGAIN Dec 28, 20:37 IST: this part replaces the owners, times and restart lines above
Priya wrote "Start" at 20:37, after "Your Secant work stays stopped until you tell me to go on." Priya's usage credits are off, so the work stops when the plan's 5-hour limit is used up. That makes a small, finished version worth more than a wide, unfinished one.

- **Team main has moved** to 49d52c9 (19:56 IST: Level 2 repair plans, approval checks). It changes remedy.py, verify.py, decide.py's neighbours and level2/. The final version must sit on 49d52c9 and keep all of its behaviour and tests.
- **Working now, three only:** builder, gap fixer, examiner. The review desk is woken once, for the final version. Auditor, failure lab and network trainer stay stopped.

| Time (IST) | Who | What |
|---|---|---|
| now | Gap fixer | One patch at a time on round 8, most harmful first: B1 (two faulty edits side by side), A1 (a CSV report read from its input table), the ledger in cents, a step without a stored query clearing the guilty change, A2 (hang on "--" lines). Then more than three faults, only if time is left. Register: register/auditor.md; cases: wrapup/gap-fixer/ |
| now | Builder | Move round 8 onto 49d52c9 and finish its guard check. Then observe.py's guard for A1, secrets left unmasked (S5), hangs A3 and A4 |
| 22:00 | Gap fixer | Last patch handed over in patches/<name>/, each with before and after on cases held back from the fix |
| 22:20 | Builder | Final version (round 9) named in CURRENT.md with a zip, whole test suite and guard set passed on it |
| 22:20 to 23:05 | Examiner | Marks main 49d52c9 and round 9 on the 100-point examination, same cases for both |
| 22:20 to 23:05 | Review desk | Review and marks of round 9 from ChatGPT and Gemini |
| 23:20 | Main chat | Handover to Priya |

- A fix that isn't proven by its time stays out of round 9 and waits for the next one.
- After 23:30 the work goes on in rounds, in the same order of harm, until the limit ends it or Priya stops it.
- No push, no merge, no page work, no Level 2 entry work, no new packages. The rules for everyone above still hold.

**21:06 IST: team main is now ea9d6e3** (Priya pushed round 6 + five dashboards, on top of 49d52c9). Wherever this plan says 49d52c9, read ea9d6e3.
