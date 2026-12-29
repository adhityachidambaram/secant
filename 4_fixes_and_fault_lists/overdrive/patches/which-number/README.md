> The patch files in this folder are for round 8. For round 9 use ../round10-on-round9/.
# Which number of the report the alert means (gap 4)

- **Applies to:** round 8, after the four earlier patches (ledger-in-cents, step-without-a-query, report-as-csv, edits-side-by-side).
- **What was wrong:** a report often holds several numbers, such as orders, tax and total. When the alert gave a number without naming its column, Secant took the first one. Nothing could then be replayed, and the answer was "not enough evidence".
- **What it does now:**
  - If the first number is the alert's number, nothing changes.
  - Otherwise the one column that says exactly what the alert says is taken.
  - If none does, the one column that agreed with the ledger on the last 3 to 7 healthy days is taken.
  - Two columns that fit equally: no choice is made.
  - The answer says which column was taken and why.
- **Files:** bundle.py, tests/test_which_number.py.

| Held-back cases (seeds 9000 to 9005, 6 of each kind) | Round 8 right | With all six patches |
|---|--:|--:|
| A count stands first, one fault | 0 | 6 |
| Another money sum stands first, one fault | 0 | 6 |
| A count stands first, two faults | 0 | 6 |
| A count stands first, healthy day | 0 | 6 |

- "Right" on a healthy day means that no change is named.
- In one of the two-fault days the second change did no harm that day (checked by replaying it alone), so naming only the first is right.
- All cases are made up. The examiner hasn't marked this.
