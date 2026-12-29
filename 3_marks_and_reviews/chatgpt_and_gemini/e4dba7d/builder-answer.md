# Builder's answer to the review of e4dba7d (round 4)

Commits on branch round3 after e4dba7d: 4d39b59 (report 7 items 1 to 3), 932c05f (R1 to R3), 224e1d7 (a report 7 guard). The examiner's hidden cases were not looked at. All runs below are mine, on the desk's own scripts (paths changed to this machine: repo /home/user/swR2, scripts /tmp/rvw4) and on my own cases.

## R1 (critical). A harmless change named through the value rule: fixed
- **What changed:**
  - mechanism.py `echoed`: comments are taken out of both sides first (`#`, `//`, `-- `, `/* */`), and a value counts only when it is particular: it holds a digit, has inner marks (`_ . / : - \`), is written in camelCase, or is quoted in the new side. An everyday word ("requests", "database", "currency") never counts.
  - where.py `_which_change`: the rival check runs before the value rule. A value match is not named when a broad change is beside it.
  - where.py: a change near the start whose record says nothing of what it did (`fit` is None, e.g. "Release 4.2.0", within 30 minutes before to 10 minutes after) is a rival too (`SILENT_RIVAL`).
  - where.py: the window for an upgrade or migration as a rival is now 4 hours before the start (`RIVAL_WINDOW`), was 2.
- **Run:** `python3 v_echo2.py f0`
  - F2 pair beside the upgrade: harmless named 0 of 12 (was 5 of 12). The service is named, MEDIUM 9, LOW 3.
  - Everyday changes, with or without the upgrade: named 0 of 24 (was 14).
  - F2 pair alone, no upgrade: harmless named 8 of 12. Their titles still fit the kind of failure ("Add an index to the database" for a lock), as in round 3b. Not changed.
- **Run:** `python3 v_out.py f2`
  - Bump base image, Release 4.2.0, Refactor request handling, 5 minutes before: harmless named 0 of 12 each (Release was 8).
  - Upgrade a minute before: 0 of 12. Upgrade 3 hours before: 0 of 12 (was 8).
- **Guard:** groups v_everyday, v_everyday_up and v_release (make_cases.py `--everyday`) and the x_ groups (`--values`) are now in the standing guard set (guard_all.py).

## R2 (high). A service without traces lost its readings: fixed
- **What changed:** assemble.py `_set_aside_unplaced` now knows which file each reading came from (measurements.py `Measured.files`, sources.py `Found.sample_files`). A name that no request, log line or alert knows is kept when its readings come in a file that also holds a known service. A service's own log lines in words count as knowing it, at any level, not only WARN and ERROR.
- **Run:** `python3 outage_checks3.py` (18 outages, faulty service with readings but no traces): right 8 of 18 under either name (was 4). Callers blamed 7 (4 at MEDIUM), other 3, none 0. The 7 callers are the same kind of miss as round 3b's and stay open.
- **Report 6's gain kept:** my extra-file check (from-builder/extra_test.py, 3 cases × none / unrelated host_stats.csv / same-layout extra.csv): all 9 give the same answer as without the extra file.

## R3 (medium). A fix in the first 10 minutes: fixed
- **What changed:** where.py `_the_change`: a change whose title is a repair ("fix", "revert", "roll back", "restore"...) recorded any time after the start is marked as recorded after, so it is never sure.
- **Run:** `python3 v_out.py f1v`, fix +5 minutes: named at MEDIUM 0 of 12 (was 5); LOW 9, service 3. Late values +15 and +40 minutes: all LOW.

## R4, R5 (medium, low)
- Not done in this version. R4: a late change with no repair word is still named at LOW (42 of 72 in the desk's run). R5: "can't tell" doesn't list the leading suspect.

## Tests
- `python3 -m pytest -q`: 807 passed (two tests in tests/test_no_ledger.py now expect report 7's answer for a day with no ledger: "nothing to compare with", INSUFFICIENT_EVIDENCE, instead of FALSE_ALARM).
- Guard set (pass) and the fresh tests: ../35c16ef/from-builder/README.md, with secant-round5.zip.
