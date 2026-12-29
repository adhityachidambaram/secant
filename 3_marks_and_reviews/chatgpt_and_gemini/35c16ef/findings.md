# Round 5 (35c16ef on eca814e): on hold, not sent to ChatGPT or Gemini
Review desk, 28 December 2026. By Priya's rule 6, critical findings are dealt with before the next review is asked for. S1 is one, so nothing of
this version was sent, and there is no chatgpt.md or gemini.md for it. All runs are mine, on the builder's recordings and on pipeline incidents
I generated, not the examiner's exam.

| Earlier finding | Does the answer hold? | What I ran |
|---|---|---|
| R1, harmless change named through the value rule | **In part** | R1's own scripts: harmless named 0 of 12 beside an upgrade, everyday changes 0 of 24, a vague release 0 of 12. But a number that matches by chance does the same: S1 |
| R2, readings of a service without traces | Yes | 8 of 18 right under either name (round 4: 4) |
| R3, a fix in the first 10 minutes | Yes | 0 of 12 at MEDIUM (round 4: 5) |
| F1, F3, F4 again | Yes | same results as on round 4; no fault closed as fine |

## Critical, open

### S1. A chance number in the errors makes Secant blame a harmless change over the guilty one (R1 through another door)
- **Where:** mechanism.py `_particular` (any token with a digit counts), where.py `_which_change` (`BY_VALUE` runs before the titles are weighed,
  and only a broad or silent change stops it, not another change that fits the failure).
- **Run (repro/v_num2.py, 9 outages: bug, refuses, lock from round3b, round4 and round5):** guilty change 5 minutes before, title says what it did
  ("Parse the currency field again", "Lower the rate limit for too many requests", "Move sessions to the database"). Harmless change 50 minutes
  before: "Show more items on the landing page", `max_items: 200` to `max_items: 500`. The service's error lines end in "(status 500)".
  - This version: the harmless change is named at MEDIUM in 9 of 9.
  - The same without "(status 500)": the guilty one is named in 9 of 9.
  - Round 3b, with the status: the guilty one in 9 of 9. So this is worse than round 3b.
- **Run (repro/v_num.py):** the harmless change alone, with a status 500 or a wait of 30 s in the errors: named at MEDIUM in 18 of 18
  (round 3b: 0 of 18). With an upgrade beside it: 0 of 18, so the rival rule holds.
- I added the number to the error lines myself. It shows what happens when the numbers meet, not how often. But 500, 30 and 100 are common in both
  error lines and settings.
- **Proposed:** (1) a value never beats another near change that fits the failure: list both and name the service; (2) a bare number counts only when
  the error line also holds the setting's own name, or the number stands in the error with the same particular unit and the title or key fits;
  (3) never count a status code (after "status", "HTTP", "code", "answered", "returned"). Ids, paths and quoted settings can stay as they are.
- **Test to add:** both scripts, also in the guard set, beside the x_ groups that the value rule was made for.

## High, open

### S2. New: an honest unusual day is now blamed on a job
- **Where:** observe.py `false_alarm` returns None after parts.py `parts_disagree` or `repeats_the_report`, and the court then goes on to name the
  first job whose table looks unusual (T7c).
- **Run (repro/make_honest.py, 40 warehouses; nothing is wrong, and report and ledger agree to the cent).** Main and round 3b close all 160 as fine.

| The day | This version |
|---|---|
| One country really sold nothing | names a job as likely cause, SEV2, LOW: 40 of 40 |
| A real big day, 80% more sales rows | names a job, SEV2, LOW: 35 of 40; can't confirm: 5 |
| A real big day, amounts 1.8 times | can't confirm: 40 of 40 |
| Amounts 1.5 times | fine: 36 of 40; can't confirm: 4 |

- "Can't confirm" is a fair price for report 7. Naming a job for a right number is not: a holiday or a sale is a common reason for an alert.
- **The answer contradicts itself and hides its reason:** severity SEV2, "the number is 0% above the ledger", and in 68 of the 75 answers that name
  a job the finding about the parts or the ledger isn't in the answer at all, because `_total_alone` only speaks when no cause was named.
- **Proposed:** when the only doubt comes from parts.py, never name a job from T7c alone: answer "can't confirm", with the parts finding as the
  reason. Name a table or job only on hard proof, such as rows held twice, or when one part is gone and another part grew by about as much.
- **Test to add:** make_honest.py beside make_h24.py's cancel and same_source, so that both sides are held.

## Checked, no fault found
- 44 pipeline incidents (seed 77101): the same answers as round 3b and round 4, 36 of 36 faults right, 8 of 8 false alarms closed.
- The whole program at level 2 on 9 doubtful days (unfinished ledger, honest unusual days): no stop. Report 8's crash did not come back there.
- The version's own tests on a fresh copy of main with the 57 patches: 808 passed. None of them catches S1 or S2.

## Still open from round 4
- R4 (a late change without a repair word is named at LOW) and R5 ("can't tell" doesn't list the leading suspect). The builder says so too.

## Not covered
- The outside audits. When S1 is dealt with they get the whole change since round 3b in one go.
- The new "first to leave its range" sentences and the denied-caller rule were read, not tested.
