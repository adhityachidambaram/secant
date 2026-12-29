Secant round 9 (builder), 28 Dec 2026
- 23 git patches on team main ea9d6e3 (round 6 + five dashboards + Adhitya's 49d52c9). Last commit 11ffdfb3 (branch round9d).
- Patch 0001 is the style fix 600cdb97 (unused imports). If main already has 600cdb97, apply from 0002 on.
- Apply: git checkout ea9d6e3 && git am patches/*.patch  (checked on a fresh copy: the same files as round9d).
- Nothing in frontend/ or web/ is changed. Not merged, not pushed.
- patch_list.txt: the commits; changed_files.txt: the files.

New over round 6 (what main has now), in plain words:
- Round 7 and 8 work: faults that cancel each other inside one table or across two; a part of a table gone short; ids never added up as amounts;
  a rare number brought in by a change; real-system signs (a service restarted small, a database held back); late-logged changes handled carefully.
- Who calls whom: every answer lists links between services as confirmed, probable or suspected (never a cause by itself).
- Auditor A1: a report is never closed as fine when the alert's own number differs from the one read for it.
- Gap fixer's A1, A2: a report given as a CSV with a row a day is read as the report; a text with many comment lines no longer hangs.
- Gap fixer's B1: two or three faulty edits side by side in one query are each named; none is cleared by a false reason.
- Auditor S5: 12 more kinds of secret masked (GitLab, Hugging Face, SendGrid, Google sign-in, webhook secrets, Slack webhooks,
  storage keys, Basic sign-in headers, "the password is ...", quoted pwd, phone numbers after words like "call", IPv6).
- Auditor A3, A4: one very long log line no longer hangs the injection check or the masking.
- Style check: the style fix took three names out of where.py that round 8 uses; they are back (without them it would crash).

Checks run on this exact commit: ruff check passes; scripts/check_setup.py says Ready; GitHub's 66-incident check (seed 62): 65 right,
the one wrong answer (0029, duplicates + a new kind of order) is the same one main gives, so the strict check fails there as it does on main.

Not in it: the reason behind 0029 (two explanations each close the gap to the ledger, and the court settles on one at MEDIUM; it should not settle) is on round 10's list; gap 6 (calibrated confidence) is unfinished and left out; the auditor's other faults (A5 to A12, B2 to B10) are open.
All figures are the builder's own runs on made-up cases. Nothing here is marked by the examiner yet.
