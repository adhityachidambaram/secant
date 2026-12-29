# Secant round 10, work in progress (builder): unmarked

- **What this is:** 38 patches on team main 600cdb97. The last commit is 6b0041e0, on branch round10b.
  - Apply them with: git checkout 600cdb97 && git am patches/*.patch
  - The bundle secant-round10-wip.bundle holds the same branch.
- **What it adds over round 9 (11ffdfb3):**
  - The gap fixer's 14 patches: a ledger kept in cents; a step with no stored query; which number the alert means; many faults at once; ledgers by region and two ledgers that disagree; limits on files that never finish loading; failures written as words; day-or-month-first dates; numbers with units; copies that changed since the night; doubled rows beside faulty edits; days with dozens of edits.
  - Review W1: a busy backup container no longer goes first in outages, and the division by zero is guarded.
  - Healthy days: a holiday or a quiet day no longer makes every part look short. A busy day's real extra rows are no longer doubted as a repeated ledger.
- **Fresh cases from seed 9681 (made by me, held back):**
  - Busy-day, holiday and one-part-sale days called healthy: 96 of 96 (main 15).
  - Double faults caught: 96 of 96 (main 0).
  - Rows loaded three times still caught: 32 of 32.
  - Calm days: 64 of 64.
- **Tests that passed:**
  - The style check (ruff) on the latest commit.
  - The same fresh healthy-day and double-fault checks on this combined version (same figures).
- **Not run yet on bdfd4a43:** the whole suite, the guard set, the setup check, and GitHub's 66-incident check.
- **Known loss:** one real-system (TeaStore) outage goes back to main's answer because of the W1 fix (6 of 7 against round 9's 7).
- Not marked by the examiner. Not merged and not pushed. Nothing in frontend/ or web/ is changed.
