> The patch files in this folder are for round 8. For round 9 use ../round10-on-round9/.
# A ledger kept in cents or thousands (gap 4)

- **Applies to:** round 8, with `git am`. Needed by step-without-a-query, so put this one in first.
- **What was wrong:** the ledger's 1,234,500 cents were compared with the report's 12,345, and an innocent job was blamed at MEDIUM, on healthy days too.
- **What it does now:**
  - When ledger and report differ by the same power of ten (100, 1,000 or a million, either way) on all of the last 3 to 7 earlier days, the ledger is read in the report's unit.
  - When only today's ledger number is in another unit, its own past shows it, as long as the report stands at its usual level.
  - A report that itself jumps by a hundred stays a fault.
  - The answer says that the unit was changed.
- **Files:** bundle.py, tests/test_ledger_unit.py.

| Held-back cases (seeds 9000 to 9005, 6 of each kind) | Round 8 right | With the patch |
|---|--:|--:|
| In cents every day, a real fault | 0 | 6 |
| In cents every day, healthy | 0 | 6 |
| In thousands every day, a real fault | 6 (all LOW) | 6 (all HIGH) |
| In cents today only, a real fault | 0 | 6 |
| In cents today only, healthy | 0 | 6 |
| Report itself 100 times too high | 6 | 6 |

- **Sure and wrong:** 24 of 30 before, 0 of 30 now (first five rows).
- Of the 12 healthy days, 10 are closed as fine and 2 end as "can't confirm" because of the check of a total's parts. No cause is named in any.
- Other units, such as another currency, aren't recognised.
- All cases are made up. The examiner hasn't marked this.
