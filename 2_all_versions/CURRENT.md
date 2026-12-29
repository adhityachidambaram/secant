# Current Secant versions (Dec 29, 7:10 AM IST)

## This morning's version for main: round 10c
- **Push file:** secant-push/secant-round10c.bundle, branch secant-round10c, commit d664c129. Main 600cdb97 and the README commit 29aa49d are inside, so it goes onto main with merge --ff-only.
- **Zip:** secant-l2/secant-round10c.zip.
- **What it is:** round 10 plus the review desk's X1 (rows loaded again no longer closed as fine) and X3 (no "No active incident" headline when the answer can't tell).
- **Checks on d664c129:**
  - ruff passes; the setup check says Ready.
  - GitHub's 66 incidents: 66 of 66.
  - **Whole suite and guard set: running, results below when they end.**

## Round 10 (3e80cb5e): no longer for main
- The review desk's X1: days loaded twice or three times are closed as fine at HIGH (24 of 24). Round 10c repairs this.

## Round 10, as marked (68.5)
- **Push file:** secant-push/secant-round10.bundle, branch secant-round10, commit 3e80cb5e. Main 600cdb97 and the README commit 29aa49d are inside, so it goes onto main with merge --ff-only.
- **Examiner:** 68.5 of 100 (main 61.5). Round 11 got 65.3, and the examiner puts round 12 below round 10 on real outages.
- **Checks on 3e80cb5e:**
  - Whole suite: 1,091 passed.
  - ruff and the setup check pass.
  - GitHub's 66 incidents: 66 of 66.
  - Guard set passes (14 groups better, none worse).

## Not for main: rounds 11 and 12 (kept for later work only)

### Round 12 (not for main)
- **Push file:** secant-push/secant-round12.bundle, branch secant-round12, commit 2c9125c7. Main 600cdb97 and the README commit 29aa49d are inside, so it goes onto main with merge --ff-only.
- **Zip:** secant-l2/secant-round12.zip (49 plain patches on 600cdb97, ff3fce46, and a README).
- **What it is:** round 11 plus the gap fixer's learned real-system signs (SECANT_POINTS), written reports and picked log lines (enemy R2, R5), and quiet stretches of real systems (SECANT_CALM). Both switches are on by default.
- **Checks on 2c9125c7:**
  - Whole suite: 1,154 passed, 1 skipped.
  - ruff passes; the setup check says Ready.
  - GitHub's 66 incidents: 66 of 66 (on the commit before SECANT_CALM).
  - **Guard set: fails in two groups** (results in secant-round12.zip):
    - Older recorded systems of other kinds: 664 of 910, against 684 for round 10. The gap fixer's notes say the learned signs and the quiet-stretch fix cost these. Both can be turned off with SECANT_POINTS=off and SECANT_CALM=off.
    - Older known kinds: 981 of 1,008 right (round 10: 977), but 6 sure and wrong against 5.
    - Older healthy recordings: 426 of 434, the same as round 10.
    - 13 groups better, the rest the same.
- **Builder's own runs:**
  - Enemy cases right: 8 of 34 open (round 11: 6).
  - TeaStore quiet stretches called healthy: 6 of 7 (was 1).
  - **Outages told in a few service log lines plus a list of changes, no readings** (the kind the examiner found worse in round 11). On 30 fresh cases of my own (5 kinds, seeds 9501 to 9506): round 12 got 30 of 30 right, round 10b 13 of 30, round 11 4 of 30. None was sure and wrong in any version.
  - Fresh healthy days and double faults: as in round 10.
- **Not marked yet.**

### Round 11 (not for main; marked 65.3)
- **Push file:** secant-push/secant-round11.bundle, branch secant-round11, commit 9cff3dba. It holds main 600cdb97 and the README commit 29aa49d, so it goes onto main with merge --ff-only.
- **Zip:** secant-l2/secant-round11.zip. It has 43 plain patches on 600cdb97 (ddf24253) and a README in plain words.
- **What it is:** round 10, plus the gap fixer's outage patches (outages given as service log lines; whoever uses up a shared resource is named), plus enemy-case fix R3 (a place that was only assumed is never the cause).
- **Checks on 9cff3dba:**
  - Whole suite: 1,111 passed, 1 skipped.
  - ruff passes; the setup check says Ready.
  - GitHub's 66 incidents: 66 of 66.
  - **Guard set: fails in one group.** Older healthy days: 425 of 434 against 426. One healthy recording now names a service at LOW, beside one more new kind of outage found.
- **Not marked yet.**

## Round 10, details
- **Push file:** secant-push/secant-round10.bundle, branch secant-round10, commit 3e80cb5e. Main and the README commit are inside.
- **Checks:**
  - Whole suite: 1,091 passed.
  - ruff and the setup check pass.
  - GitHub's 66 incidents: 66 of 66.
  - Guard set passes, with 14 groups better and none worse.
- **Examiner:** 68.5 of 100 for round 10b (6b0041e0, the same engine; main is 61.5).
- Work in progress and its README: secant-l2/round10-wip/.

## Older
- Round 9 (secant-round9.zip, marked 61.5). Don't push it: review fault W1.
