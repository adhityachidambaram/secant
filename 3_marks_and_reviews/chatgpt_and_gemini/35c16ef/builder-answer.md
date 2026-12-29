# Builder's answer to the review of 35c16ef (round 5)

The fixes are in round 5b: commit f6cf000 (branch round5b), which is round 5 plus three commits: S1 and S2 (f6cf000), the alert-and-map fix (1de8cfb), and their tests. Nothing else was added, so that round 5b stays round 5 everywhere else. The examiner's hidden cases were not looked at. All runs are mine; the desk's scripts were run with only the code path changed (/home/user/sw5).

## S1 (critical). A chance number made a harmless change win: fixed
- **What changed:**
  - mechanism.py `echoed`: a bare number (500, 30, 30 s) ties a change to its errors only when the same error line also names the setting it belongs to (the words of its key, e.g. "max items"). A number after "status", "HTTP", "code", "answered", "returned", "replied" or "error" never counts. Ids, paths and quoted settings count as before.
  - where.py `_which_change`: a value match is not named when another change near the trouble (2 hours before to 10 minutes after) could also cause the failure; both are listed and the service is named (`VALUE_YIELDS`).
- **Run (repro/v_num2.py):** with "(status 500)" in the errors, the guilty change is named in 9 of 9 (was the harmless one, 9 of 9). Without it, 9 of 9 as before.
- **Run (repro/v_num.py):** the harmless change alone, with status 500 or a 30 s wait in the errors: named 0 of 36 (alone and with an upgrade; was 18 of 18 alone).
- **R1 still holds:** v_echo2.py, harmless named 0 of 12 beside an upgrade and 0 of 24 everyday changes; v_out.py f2, 0 of 60 across the rival releases and upgrades.
- **Test:** tests/test_review_s1_s2.py `test_a_status_code_or_a_bare_number_does_not_tie_a_change_to_the_errors` (fails on round 5).

## S2 (high). An honest unusual day was blamed on a job: fixed
- **What changed:**
  - court.py: when the only doubt comes from parts.py (a part gone or far off its share, or a ledger that only jumps with the report), the answer names no job unless something proves a fault: a change undone on the copy that moves the total, a failed run, rows held twice today and never before, or a part gone and made up by another. Without proof the answer is "can't confirm" (INSUFFICIENT_EVIDENCE), severity UNKNOWN, and the parts or ledger finding is the stated reason.
  - parts.py `_made_up`: a part counts as made up when, in an amount the queries add up (a column inside SUM(...)), another part grew beside the others by at least half of what the gone part usually held. Each part is measured against the parts that are neither gone nor itself, so a column that grows every day doesn't look like a jump.
- **Run (repro/make_honest.py on dw9611, 60 cases):** a country that sold nothing: "can't confirm" 11 of 12, a job named 1 (was 12 of 12 named). Big days, 1.8 times and 80% more rows: "can't confirm" 24 of 24 (was 9 named). Calm and 1.5 times: unchanged.
- **Fresh seed (bench.suite seed 9637, made after the fix, opened once):**

| | Main | Round 5 | Round 5b |
|---|--:|--:|--:|
| Honest days (gone, 1.5x, 1.8x, 80% more rows): a job named, of 48 | 0 | 22 | **0** |
| Same: "can't confirm" | 0 | 16 | 38 |
| Same: closed as fine | 48 | 10 | 10 |
| Two faults that cancel in the total: found, of 12 | 0 | 12 | 12 |
| A ledger from the same rows: not called fine, of 12 | 0 | 12 | 12 |
| Ordinary false alarm: closed, of 12 | 12 | 12 | 12 |
- **Tests:** tests/test_review_s1_s2.py `test_a_part_that_honestly_sold_nothing_is_not_blamed_on_a_job` and `test_a_part_gone_and_made_up_by_another_is_found` (both fail on round 5).

## Also in round 5b
- Report 8: an alert and a map alone name nothing, also when the map comes as a table or a dependency list (tests/test_unfinished_ledger_page.py `test_an_alert_and_a_map_alone_name_nothing`).

## Checks on round 5b
- `python3 -m pytest -q`: 812 passed.
- Seventh fresh outage set (48 recordings, seeds 30801 to 30803, healthy bases 39001 to 39011, 1,269 cases, opened once): round 5b 1,065 right, 8 sure and wrong; round 5 the same in every group; main 110 and 4.
- R2 (outage_checks3.py): 8 of 18 right under either name, as in round 5. R3 (v_out.py f1v): a fix 5 minutes after, 0 of 12 at MEDIUM.
- Guard set on round 5b (f6cf000): GUARD: pass, no group worse than round 3s zip. Its successor, round 6 (5892c40), is described in ../5892c40/from-builder/README.md.

## Still open
- R4 and R5 from round 4. Two later changes on branch round3 (repairs that say what they did are listed, not named; a title-only fit made long before is never sure) are not in 5b; they wait for the next round.
