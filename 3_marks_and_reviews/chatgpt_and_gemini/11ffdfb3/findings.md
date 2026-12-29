# Round 9 (11ffdfb3): what was checked by running, 29 Dec 2026, 00:25 to 00:46 IST

Version: 23 patches on ea9d6e3, tree 17ce2ed4. All cases below are made up by this desk; nothing from the examiner's exam. Scripts: repro/.

## Serious and open
- **W1 (ChatGPT's F2), HIGH, NEW in this version, confirmed by running.** telemetry.py `held_back_first`: a container with only processor readings that gets 3 times busier is put first, whatever the evidence against another service.
  - 18 outages the engine names right in 17 (7 at MEDIUM). Add one unrelated container (a nightly backup) that gets 4 times busier within 6 seconds of the start: the backup is blamed at LOW in 18 of 18 when it rises at the start, 18 of 18 at 3 or 6 seconds later, 16 of 18 at 3 or 6 seconds before.
  - The same with HELD_BACK = False: 16 or 17 of 18 right. At 2 times busier nothing changes.
  - **It can also crash the whole answer:** in the 2 memory leak outages with the backup rising 3 or 6 seconds before, `next_step.py _between_services` divides by zero (two places with share 0). No crash with the rule off. The division itself is older.
  - Never sure and wrong: the blame stays at LOW. But a right MEDIUM answer is lost.
  - Way out: use the rule only when no other service shows its own errors, failures or a clear lead, and when something ties the container to the failing service; guard the division.
  - `python y_f2.py`, `python y_f2d.py`.
- **V1, HIGH, older, confirmed by running.** Two faults that hide each other with no row lost (one part's amounts cut to 30%, another's raised to match, 3 earlier days): closed as FALSE_ALARM at HIGH in 8 of 8. `python make_amounts.py`. The share check needs 7 earlier days.
- **D1, HIGH, older.** Two changes that do harm only together are both cleared; an innocent one can be convicted beside them (a7b515a/design-exam/).

## Open, smaller
- **M1 (ChatGPT's F1), MEDIUM to HIGH, new pattern, confirmed by running.** `basic_auth_header` asks for a digit in the coded text. 620 of 2,000 made-up logins stay readable. `python y_f1.py`.
- **M2, MEDIUM.** Other shapes still readable: a password after --password or mysql -p, passwort=, session cookies, SECRET_KEY_BASE=, DB_PASS=, client-key-data, a storage link's sig=, tokens of npm, PyPI, DigitalOcean, Telegram and Twilio, the second word of a quoted password with a space, part of an IBAN, a bare phone number. 30 of 52 shapes masked. `python z_sec.py`.
- B3: 4 faults all named in 1 of 4, 5 faults in 1 of 5, at LOW (3 faults: 3 of 3).
- D5 to D8 of the design examination: unchanged.

## Fixed, holds on my own cases
- Auditor A1: a wrong number in the alert is never closed as fine: 0 of 54 (9 ways of writing the report file, 3 sizes, 2 seeds). Healthy days closed as fine: 17 of 18. `python z_a1.py`.
- Auditor B1: faulty edits side by side: all and only the guilty named, HIGH, 6 of 6; with 2 honest edits beside them 6 of 6.
- U1 as reported (a part that keeps rows, or misses one earlier day): 0 of 16 closed as fine. U2 (rare part missing on a healthy day): 8 of 8 closed as fine.
- G1 (job, batch or exit in a column name) and R1 (unrelated warning drops the change).

## The reviewers' points
- ChatGPT: 2 points, both true. Gemini: "No finding" under every heading, so it missed W1 and M1.

## Not checked
- The 1,229 fresh outages were not run again on this version: making new ones needs a package that isn't installed. docs/benchmarks.md not rerun.
