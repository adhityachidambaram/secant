# Builder's answer to the findings on 2e70cb9 (round 3b)

Fixed in commit 2ecd809 (branch round3). Every check below was run with the review desk's own scripts in repro/, with only the paths changed
(code /home/user/swR2, work folder /tmp/rvw), on the same seeds (outages: round4/base; pipelines: `bench.suite build --seed 77101 --n 2`).
The examiner's hidden cases were not looked at. Whether the fixes cost anything elsewhere is decided by the guard set and the fresh test (below).

## Critical

### F1. A fix made after the outage is blamed: fixed
- **Change:** where.py `_the_change`. A change recorded more than 10 minutes after the trouble began whose title says it repairs (fix, hotfix,
  revert, roll back, restore, mitigate, raise or lower something after or because of...) is never named; it stays listed. Any other change
  recorded after the start can be named only below MEDIUM, with the reason that its recorded time would have to be wrong.
- **Run (outage_checks.py):** the four hotfixes 40 minutes after the start: named 0 of 4 at MEDIUM (was 3 of 4). "Shorten the database lock
  timeout" (no repair word) is named at LOW, which the finding allows. The change 5 hours later: LOW (was MEDIUM).
- **Kept:** the guard groups late_record and clock_off (guard run below).

### F2. A harmless specific change is blamed beside a guilty upgrade: fixed
- **Change:** where.py `_which_change`. When an upgrade, migration or rewrite (a change that could do anything) falls between two hours before
  and ten minutes after the start, it is a rival to any specific change: nothing is named, the service is, and both changes are listed.
- **Run (outage_checks.py C1):** the service is named and the specific change is not, 3 of 3 (was the harmless change at MEDIUM, 3 of 3).

### F3. A real fault on a quiet day is closed as "no incident": fixed
- **Change:** observe.py `false_alarm`, `ledger_in_doubt`; court.py `_cannot_tell`. Doubt about the ledger never closes an incident and never
  says "no discrepancy". Strong doubt (the ledger far from its own past and a note from outside the pipeline that it is unfinished, dated the
  ledger's own day, and no job saying work was skipped or done twice) gives "report and ledger disagree, I can't tell which is wrong"
  (INSUFFICIENT_EVIDENCE, LOW) unless undoing a change on a copy brings the report to the ledger; then that cause stays, at LOW at most. Weak
  doubt only lowers the answer to LOW. A note from a job on the way to the report speaks about that job's work (report 5, weakness 3).
- **Run (ledger_checks.py):** 16 quiet-day cases, with ledger history or with the unrelated settlement note: answers with the rule on are now the
  same as with it off, 12 right of 16 either way, none closed.
- **F11 (same fix):** the note has to be dated between the ledger's day and the alert's day, and come from outside the pipeline.

### F4. A guilty edit logged late is ruled out once the data has grown: fixed
- **Change:** trial.py `_after_its_run`. When the recorded time says after the run and the data can't overrule it (data changed since, or can't
  tell), the change is neither cleared nor certain: it keeps its suspect place, and decide.py caps any answer naming it below MEDIUM.
- **Run (dw2.py late, ctl.py rule):** rows grown 3%: right 4 of 4, at LOW (was 2 of 4 right, with something else named). Without the growth:
  right 4 of 4 at MEDIUM or HIGH, as before.
- **Same rule, report 5 weakness 2:** an edit after the last run of the job that wrote the number, whatever job it changed, now falls under
  this check too.

## High

### F5. A service whose name extends another's is taken for its copy: fixed
- **Change:** ingest/anything/spans.py. A name is read as a copy only when what follows the service's name looks machine-made (holds a digit, or
  only the consonants Kubernetes draws from). "order-history" and "pay-worker" stay services; "order-7c9d8f6b5c-x2k9p" and "cart-abc12" are copies.
- **Run:** unit check of `pod_names` on those names. The 18 outages of outage_checks3.py, run on 8617b53: the version with a hyphenated namesake (X-worker) and the control without it (Xworker) now give the same answer on all 18, so the name no longer decides. Both: 4 right, 9 a caller blamed (4 at MEDIUM), 2 another service, 1 the namesake (the same in the control, so not a name mix-up), 2 no name. Those wrong answers are not F5; they stay open.

## Medium, done at the same time
- **F6:** sources.py. A file is skipped as an answer key only when its name says so and its content is one small document whose top level holds
  answer words (expect, expected, root_cause, answer...) and no list of timed records. A change list saved as labels.json is read.
- **F7:** mechanism.py. A harmless word that only qualifies what follows ("text column", "test provider") no longer makes a change inert, and a
  title that opens by doing something to what runs ("Parse ...", "Change ...") acts. outage_checks.py: 3 of the 5 now named (were 0). "Upgrade
  monitoring agent" counts as an upgrade (a rival); "Drop the currency column owner no longer uses" is still read as inert.

## Not done yet
- F8 to F10, F12 to F21. F16 stays as reported (two wordings not recognised).

## Checks run on the version that goes out (e4dba7d, secant-round4.zip)
- **Tests:** `python3 -m pytest -q`: 807 passed.
- **Guard set:** `GUARD_TMP=/tmp/guard_new python3 SECANT_RESEARCH/breaking_kit/guard_all.py --code .` against round 3's zip: pass, no group worse. One rule from report 6 (name a lone upgrade at LOW) was taken back because it dropped harmless-near-deploy from 90 to 51 of 99.
- **Fresh round 5** (46 recordings, 11 healthy bases, made after every change; `make_cases.py --recordings round5/recordings --base round5/base --cases /tmp/c5 --deploys --round3 --words --values`, then `run_kit.py --cases /tmp/c5` per version): right 1,006 of 1,173 (round 3b 990, main 102); sure and wrong 0 (round 3b 12, main 3). Results in SECANT_RESEARCH/breaking_kit/round5/results/.
- **F4 recheck:** dw2 late edit with rows +3%: right 4 of 4 at LOW.
