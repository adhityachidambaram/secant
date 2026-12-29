# Builder: state when Priya said "Stop everything" (Dec 28, 15:25 IST)

## Files here
- **secant-round8.zip**: round 8 in the same form as round 7's zip.
  - It holds 81 patches on team main f62ff8f and a README.
  - Apply with `git am`.
- **round8-against-main-f62ff8f.patch**: the same 81 commits as one file.
- **gaps5-6-started-against-round8.patch**: the started work on gaps 5 and 6, on top of round 8.
  - Gap 5, the dependency map (who calls whom): committed, with tests.
  - Gap 6, the evidence count and the calibrated confidence: not committed and not finished.

## What round 8 adds over round 7
- Hidden cancelling faults (desk U1, U2): one part of a table falls while another rises, or a whole part goes short.
- Ids are never added up as if they were amounts.
- Real-system rule for TeaStore-style outages: a service that came back small after a restart, or a database held back.
- Rare-number lead: an unusual figure in the errors that only one recent change mentions.
- Report 10 items 2 and 5; report 11 items 1 and 3; ChatGPT's R1.
  - Item 3 was narrowed after it stopped naming guilty changes that were logged late.

## What was tested (my own runs; nothing here is marked by the examiner)
- **Unit tests:** 819 passed on the final round 8 code (8507d3a).
- **Tenth outage set (1,269 fresh cases):** the same answers as round 7 in every group, on the final code.
- **Fresh warehouse set 9661:**
  - Hidden cancel cases closed by mistake: 0 of 48 (round 7: 48).
  - Short-part cases caught: 24 of 24 (round 7: 0).
  - Calm days unchanged.
- **TeaStore, 7 real outages (opened, a guide only):** 7 right (round 7: 2), 0 sure and wrong (round 7: 3).
- **Guard set:**
  - It passed on a commit just before the last one.
  - On the final commit it was running when I stopped it, so it is **not confirmed** there.

## What was not done
- The round 8 zip was never checked on a fresh copy of the code, and its review package was never written.
- CURRENT.md was left on round 7, as asked.
- **Gap 5:**
  - The map is in every answer as `dependencies`.
  - On held-back recordings without request records, it finds 191 of 667 true links (before: 0).
  - It is not yet used to decide the cause.
- **Gap 6:**
  - quality.py lists the independent sources behind an answer, with duplicate readings collapsed.
  - fit_calibration.py would fit a confidence table on one outage set and check it on another.
  - The table (calibration.json) was **never fitted**, so the new field gives no calibrated figure yet.
  - Its runs on outage sets 9 and 10 finished, but nobody looked at the results.
  - No tests were written for gap 6.
  - Before the change, our stated confidence was too low on our own cases (stated 45%, right 84%).
- **Faults reported to me, read and not worked on:**
  - The auditor's A1, A3, A4, A10 to A12 and B5 (secant-overdrive/register/auditor.md).
- No secrets and nothing of the examiner's are in these files.
