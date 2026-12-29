# Builder's answer to findings.md on 5892c40 (round 6)

The zip with these fixes: ../../secant-l2/secant-round7.zip (a7b515a); its package: ../a7b515a/from-builder/README.md.

Answered in round 7 (branch round7, commits d9b3c24 to 3208801 on top of 5892c40; the zip and its commit are named in ../../secant-l2/CURRENT.md once made).
Each fix is a general rule, not a match for the desk's cases. Each was checked on the desk's own cases (seen) and, where a fresh set could be made,
on cases made after the fix from a bench seed used for nothing else (seed 9651). All figures are mine, not the examiner's.

## Critical

### T1. Two faults that cancel out, closed as fine when the parts check looks away: fixed
- **Checked:** yes, all three shapes (a part missing on one earlier day, another steady text column first, an ENUM column).
- **Rule:** parts.py `_splits` looks at every column that splits a table into a few parts on every day, not only the first. A part may be missing
  on an earlier day: the part counts need only stay within 2 to 12. Text, ENUM and other text types count. A whole-number or true/false column counts
  only when it holds the same values on every earlier day (a code, not a quantity).
- **Desk's cases (seen, seeds 77101 and 881):** gap day closed as fine 0 of 44 (round 6: 44), second text column 0 of 44 (44), ENUM 0 of 44 (8 of 8 in the desk's run).
- **Fresh (seed 9651, 24 of each):** gap day closed 0 (round 6: 24), second text column 0 (24). Plain cancel unchanged (21 of 24 named, 3 can't confirm).
- **Honest days:** the warehouse honest set (seed 9637) answers exactly as round 5b; calm and unchanged days are still closed (null_none and refunds 24 of 24 closed).

### T2. A harmless change recorded minutes after the outage began, named at MEDIUM: fixed for MEDIUM; still named at LOW in 3 of 9
- **Checked:** yes, 3 of 9 at MEDIUM.
- **Rule (where.py `_the_change`):** a change recorded after the trouble began, by any amount, is never sure. And when it would be named by a value
  in the errors, the service's error lines between the start and the change's record must carry that value too; if they don't, the trouble was there
  before it and the change isn't named.
- **Desk's cases:** v_ext1 C1: the later change at MEDIUM 0 of 27 (was 3 at 120 and 540 s). v_ext2: the later change at MEDIUM 0; the service is named at
  MEDIUM in 6 of 9, the later change at LOW in 3 of 9 (the rate-limit cases, where errors of the same kind but without the value came before it).
- **Guard groups late_record and clock_off:** see the guard result in the round 7 README.

## High

### T3. The service whose access rules changed let off, its caller blamed: fixed
- **Checked:** yes.
- **Rule (where.py `_denied_caller`):** the caller is not blamed while the server has a change of its own near the start that can cause access failures.
  Lines that Secant marks as attempts to give instructions are left out here too. Also mechanism.py: access-rule words (policy, ACL, allow list,
  deny list, grant, revoke, restrict, privilege, RBAC) now count as changes that can cause access failures.
- **Desk's cases (v_ext1 C2):** the server's change is named in 45 of 45 (5 variants of 9), 40 at LOW and 5 at MEDIUM; the forged line no longer moves
  the blame (was 9 of 9 on the caller).

## Medium

- **T4. A repeated id, host or quoted word: fixed.** where.py `_which_change`: when the change that brought the value in can't make the failures the
  errors show (its kind doesn't fit), a repeated value is never sure; and a change that can make them is named first, the other beside it.
  v_quote: harmless change at MEDIUM 0 (was 23 of the 27 cases where it stood alone); beside the guilty change, the guilty one is named first in 27 of 27 host, id and quoted-word cases (was 4).
- **T5. An honest move of sales from one part to another names a job: fixed.** parts.py `_made_up`: a part that grew by rows as well as by amount,
  by about the gone part's usual rows, is a relabel, not proof. Desk's cases: 1 of 44 named (was 41). Fresh: 1 of 24 (round 6: 23).
- **T6. A part's name shown unmasked: fixed.** Part names go through the same redactor as every other text (v_text: the address no longer stands in the answer).
  An empty name is shown as "(empty)", apart from a part called "None". A made-up token like "customer-secret-4821" is not masked; the redactor doesn't mask it elsewhere either.
- **T7. A job-run table taken for readings: fixed.** assemble.py `_readings_shaped`: a table with exit codes, attempts, retries, runtimes, run ids, job names
  or rows read and written is a table of job runs (files_claims: all four shapes now kept).

## Low
- A day whose amounts net to about zero: shares are no longer read when the day's total is under a fifth of its usual size (v_rest: no false doubt).
- `_total_alone` now fills root_summary.
- Not changed: the undated change list saved as expected.json; honest identical rows three times as many as usual (LOW, as before); a file that fails halfway;
  readings of one unknown service; one budget step per table; English words only; fewer than 3 earlier days.

## Also in round 7
- Report 9, item 5: two faults that cancel, each in its own table (a part gone from one table, another table's numbers moved by just what brings the total back,
  shown by putting that table back as it was the day before on a copy). Both jobs named, at LOW. Fresh (seed 9651): both named 18 of 24 (round 6: 0);
  honest cases of the same shape unchanged (20 of 24 right, 4 named at LOW, as round 6).
- Report 10, item 1: a day that isn't settled is no false alarm in the result file; the page shows "Impact not known", never "No impact"; nothing is offered
  to fix; the line on the share of right test answers isn't shown beside a doubt.
