# A report given as a CSV table (auditor's A1) and the hang on comment lines (A2)

- **Applies to:** round 8, with `git am`. Doesn't need the other patches.
- **What was wrong (A1):** a CSV with one row a day was read as measurements about the report, not as the report. The number came from the table before it, which fits the ledger, so a wrong report was closed as fine at HIGH.
- **What it does now:**
  - A CSV named after a table that a run, a query or the alert names, with a day in every row, is read as that table.
  - When the alert gives no number, the report's own number for the day is read from its table: its one number, or the one that followed the ledger on earlier days. With two numbers and nothing to tell them apart, none is taken.
  - Both are written down under "assumed".
- **A2:** the pattern that recognises a query can't be split in many ways any more. 20,000 comment lines take 0.004 seconds; 24 took 1.6 seconds before, doubling with each line.
- **Files:** ingest/anything/assemble.py, rows.py, recognise.py, tests/test_report_as_csv.py.
- **Still wanted from the builder:** the guard in observe.py (the alert's own number differs from the "published" one and no later run explains it: never FALSE_ALARM).

| Held-back cases (seeds 9000 to 9007, 8 of each kind) | Round 8 | With the patch |
|---|--:|--:|
| Wrong report closed as fine | 18 of 64 | 0 of 64 |
| Right report closed as fine, as it should be | 10 of 16 | 16 of 16 |
| The right number stated | 48 of 80 | 80 of 80 |

- **The auditor's own cases (p3.py):** closed as fine 12 of 20 before, 0 of 20 now.
- All cases are made up. The examiner hasn't marked this.
- **Run again:** `python a1.py <code> 9000 8` in secant-overdrive/gapfixer/lab/.
