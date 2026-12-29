# Faulty edits side by side in one query (auditor's B1)

- **Applies to:** round 8 (f1e9455 in my copy, 81 patches on f62ff8f), with `git am`. Doesn't need the other patches.
- **What was wrong:** the first edit could only be taken out together with the later ones, got all the credit at HIGH, and the other guilty edits were cleared.
- **What it does now:**
  - A line that an edit added is taken out by deleting exactly that line, when it stands there once.
  - Edits that rewrote the same words come out together, as few as possible, and all that move the number are named.
  - The proposed patch takes them out latest first, so it applies.
- **Files:** edits.py, undo.py, repair.py, case.py, one place in remedy.py (`_plan`, the line that builds `causes`; main 49d52c9 changed lines right below it), tests/test_edits_side_by_side.py.

| Held-back cases (seeds 9000 to 9005, 6 of each kind) | Round 8 right | With the patch |
|---|--:|--:|
| 2 lines added at one spot | 0 | 6 |
| 3 lines added at one spot | 0 | 6 |
| 2 factors in one line | 0 | 6 |
| One value rewritten twice | 0 | 6 |
| A guilty line, then an agreed one there | 3 | 6 |
| An agreed line, then a guilty one there | 6 | 6 |
| A guilty line beside a harmless one | 6 | 6 |
| One value rewritten twice, and a fault elsewhere | 0 | 6 |
| **Together** | **15 of 48** | **48 of 48** |
| Sure, but wrong or not complete | 31 | 0 |

- **The auditor's own cases (inter.py):** two factors 0 of 6 before, 6 of 6 now. Three factors 0 of 6, now 6 of 6. One factor beside 4 honest edits 6 of 6 both times.
- **Secant's tests:** the 652 quick ones and the 170 slow ones pass.
- All cases are made up, by me. The examiner hasn't marked this.
- **Run again:** `python b1.py <code> 9000 6` in secant-overdrive/gapfixer/lab/.
