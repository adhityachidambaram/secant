# Round 3 plan (written 27 December 2026, before its fresh tests are built)

Order, by the examiner's prices and the coordinator's list: false comfort when nothing was compared (counted from report 3), two outages at
once (5.2), the ledger never doubted (3.6), a busy healthy system accused (2.5), thin history (2.0), then the outside claims: shared words
(4, 7, 8), edits that hide each other (6), log lines that are not real writes (3), a wrong map or clock (1).

## Hypothesis 7: no comfort without a comparison
- **Change:** when the alert names its number's column and the table lacks it, there is no number (no stand-in column). A mean, rate or share
  split over several rows of a day is not added up. Report and ledger "agree" only within 5%; a wider tolerance means they cannot be compared.
- **Fresh test:** warehouse incidents on seed 9314 with a ledger, broken days and false alarms, each as built and with the number's column
  renamed so nothing can be compared (make_h7.py).
- **Proved wrong if:** any `renamed` case still ends in "no incident" (false comfort); or any `plain` case changes its answer; or the full
  test suite or the 2,352 older outage cases change.
