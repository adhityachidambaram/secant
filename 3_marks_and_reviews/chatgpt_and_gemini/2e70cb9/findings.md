# Findings on 2e70cb9 (round 3b), checked

ChatGPT and Gemini each audited this version on their own (chatgpt.md, gemini.md). Every point below was checked against the code, and run where
that was possible. Their agreement was not used as proof. Scripts: repro/. The unit suite was run again here: 807 passed.

| | Points | Confirmed by running | Seen in the code | Wrong | Can't tell |
|---|--:|--:|--:|--:|--:|
| ChatGPT | 21 | 15 | 3 | 3 | 0 |
| Gemini | 32 | 8 | 2 | 16 | 6 |
| Both | 53 | 23 | 5 | 19 | 6 |

The 28 true points come down to 21 different faults: 4 critical, 1 high, 6 medium, 10 low. Severity is mine, by what the runs showed.
"Critical" = a wrong cause at MEDIUM or HIGH, or a real incident closed as fine. **The four critical ones need an answer in builder-answer.md
before the next version is reviewed.** Small samples: they show that the fault exists, not how often it happens.

## Critical

### F1. A fix made after the outage is blamed for it, at MEDIUM
- **From:** ChatGPT part 1 C2. **Where:** where.py `_the_change`, `_changes_near` (`<= onset + LATE`, LATE = 6 hours).
- **Run:** outage_checks.py. The only listed change is the repair, 40 minutes after the trouble began ("Fix KeyError when the currency field is
  missing", "Raise the rate limit after too many requests", "Shorten the database lock timeout"). Named as the cause at MEDIUM in 3 of 4 outages;
  a change 5 hours later too. Public main names none of them (it answers another service at LOW).
- **Why it matters:** real change lists nearly always hold the hotfix or rollback, and its title repeats the error's words.
- **Proposed (ChatGPT):** never name a change recorded after the onset without other proof that the clock is off.
- **Keep:** the guard groups late_record and clock_off. A change after the onset could be listed, or named at LOW at most.

### F2. A harmless specific change is blamed at MEDIUM while a guilty upgrade beside it is not weighed
- **From:** ChatGPT part 1 C1. **Where:** where.py `_the_change`: `able = [c for f, c in scored if f == 2]` drops every change that scores 1.
- **Run:** outage_checks.py. Guilty: a runtime or framework upgrade or migration one minute before. Harmless: a specific change 50 minutes before.
  The harmless one is named at MEDIUM in 3 of 3. Public main: LOW in 3 of 3.
- **Proposed (ChatGPT):** an upgrade near the trouble is a rival, so the answer is the service, with both changes listed.

### F3. A real fault on a quiet day is closed as "no incident"
- **From:** ChatGPT part 2 C1, N1, N2, N5; Gemini part 2 scenario 1. **Where:** observe.py `ledger_in_doubt`, `false_alarm`.
- **Run:** ledger_checks.py, note.py, last.py. Eight real faults that make the report count too much, on a day when true business was low, so the
  wrong report looks usual and the correct ledger looks odd. With the ledger's own history: 4 of 8 closed as FALSE_ALARM, and in all 4 Secant
  names the right cause when the rule is off. The 4 not closed had a gap under 11%.
- With no ledger history, one unrelated INFO line from another service ("settlement service: 3 pending retries for card batch 18, all
  delivered") closes the same 4. A line dated a week after the alert counts as well.
- **The answer also says something untrue:** outcome NO_CORRUPTION_FOUND, severity NONE, "no discrepancy against the ledger", while the two
  differ by about 32%. That is so for a ledger that really is unfinished too.
- **Proposed (ChatGPT):** use the doubt to lower confidence and ask for the ledger to be checked, not to close the incident; tie the line to
  the ledger's own job and day.

### F4. A guilty edit logged late is ruled out as soon as the data has changed a little
- **From:** ChatGPT part 2 C2, Gemini part 2 C-02. **Where:** trial.py `_after_its_run`, the "changed" branch (TIME_WHEN_CHANGED).
- **Run:** dw2.py late, ctl.py. The guilty edit is logged after its run, and the job's input rows have grown 3% since (late rows). The guilty
  edit is cleared in 4 of 4 and something else is named, twice at MEDIUM. With the rule off: right in 4 of 4, at LOW. Without the 3%: right in 4 of 4.
- **Proposed (both):** return NOT_TESTABLE instead of CLEARED. The function's own description says "a conflict to report, never a clearing".
- **Keep:** the guard group late_fix_repaired. Neither time nor data can tell these two apart, so neither edit should be cleared or certain.

## High

### F5. A separate service whose name extends another's is taken for its copy
- **From:** ChatGPT part 1 N3 (rated low there). **Where:** spans.py `_POD`: any ending of five or more letters counts ("order-history" becomes "order").
- **Run:** outage_checks3.py, 18 outages. The faulty service sends no traces and is called X-worker, with a healthy X. The healthy X is blamed in
  8 of 18 (LOW), the right one in 0. Written Xworker, so that the rule doesn't apply: right in 8 of 18.
- **Proposed (ChatGPT):** ask for more than an ending: a Kubernetes shape, a pod label, or several copies.

## Medium

- **F6. Files are skipped by name alone.** ChatGPT part 1 S1, Gemini part 1 R1. sources.py `_ANSWER`. The change list saved as labels.json was not
  read, and the guilty change was lost. Also skipped: answers.json, solution.yaml, labels.prod.json, server.key.txt. The skip is written in the
  manifest. Gemini's own three examples (truth_metrics.json, solution_config.yaml, jwt_public.key) are read normally.
- **F7. One harmless word hides a guilty change.** ChatGPT part 1 G1. mechanism.py `INERT`. "Change the text column for currency to an integer",
  "Parse currency from the new test provider" and "Upgrade monitoring agent" count as unable to break anything. The service is still named.
- **F8. Request counts of copies are averaged, not added.** ChatGPT part 1 N1. spans.py `as_services`: 100 and 200 give 150. Adding copies
  looks like falling load. The sum was run; an effect on an answer was not shown.
- **F9. A step that doesn't list its input hides the change.** ChatGPT part 2 C3. replay.py `after_change`. With the input listed, the rebuild says "did
  not run"; with an empty list it returns the old total (291,259.42) as if doubling the input changed nothing. ctl.py chain.
- **F10. Past days still add up averages.** ChatGPT part 2 R1. observe.py `_published_history` sums the column that `not_addable` refuses elsewhere.
  Seen in the code, not run.
- **F11. A ledger note counts whoever wrote it and however late.** ChatGPT part 2 N1 and N2. Run as part of F3; listed apart because it needs its own fix.

## Low

- **F12.** A change to the documentation of an alert threshold, a new dashboard panel or a renamed rule file is named, at LOW, as why the alert fired. ChatGPT part 1 N5. Run.
- **F13.** `user` is not in the list of names that depend on who runs the query; DuckDB answers "duckdb". The step returns no rows and the rebuild gives nothing, with no reason. Gemini part 2 G-02. Run.
- **F14.** An alert that names its column in other letter case finds no column: the same right cause falls from HIGH to LOW in 1 of 2. Gemini part 2 C-03. Run. Its fix (fall back to any number) would bring back the false comfort this version removed; matching without letter case is enough.
- **F15.** Rate names in other spellings are added up: averageRevenue, avgprice, moyenne. ChatGPT part 2 C4, Gemini part 2 G-01. Run. Not raised by either: real counts are refused too (orders_per_day, share_count, average_order_count).
- **F16.** Two unfinished-ledger wordings are not recognised. ChatGPT part 2 N3 and N4. The builder already reports this (0 of 10).
- **F17.** Copies named outside Kubernetes (app-v1-abc12) are not joined to app. Gemini part 1 G1. Run.
- **F18.** A title with none of the known words ("Re-architected persistence layer mapping") is never named; it is listed. Gemini part 1 scenario 1. Run.
- **F19.** A threshold change described only by its target or file name is not named; the answer is "insufficient evidence". ChatGPT part 1 G2. Run.
- **F20.** With under three past days the ledger is never doubted. Gemini part 2 C-05. True, and on the safe side.
- **F21.** One line in `look` sets a verdict twice. Gemini part 1 A1. True and harmless.

## Wrong

| Point | Why |
|---|---|
| ChatGPT 1 R1, alert kind missing | The reader always writes the kind, with or without an alert file (run). Hand-made evidence without it stops with an error; it takes no wrong path |
| ChatGPT 1 N2, level SEVERE | Same answer with ERROR and SEVERE, end to end (run) |
| ChatGPT 1 N4, second cause | Its own numbers don't pass the rule: 0.12 is not more than 0.12 (run) |
| Gemini 1 C1, dashboard and upgrade | Both its titles give the upgrade, as they should (run). Its fix changes nothing. The true part is F7 |
| Gemini 1 C2 and scenario 4, two fitting changes | The service is named and both changes are listed, on purpose |
| Gemini 1 S1, slow text rule | 100,000 lines take 0.9 seconds; the text is cut to 200 characters (run) |
| Gemini 1 P1 and scenario 5, slow with many requests | 300,000 spans take 1.1 seconds (run) |
| Gemini 1 scenario 3, service_truth.json | It is read (run) |
| Gemini 2 C-01, report equals ledger | Its example has nothing to doubt: both numbers are 95 |
| Gemini 2 C-04, one row with a rate | One row is that day's value; nothing is added up |
| Gemini 2 A-01, other time formats | Times are put on one clock before this code sees them. Later days are F11 |
| Gemini 2 S-01, hidden second statement | The checker refuses it, and files outside the copy too (run) |
| Gemini 2 P-01, slow history lookups | 0.003 seconds (run) |
| Gemini 2 R-01, healthy steps stopped | A step that can run again is run again; only one that can't stops the experiment |
| Gemini 2 scenario 3, edits that overlap | It returns a reason; nothing halts |
| Gemini 2 scenario 4, endless loop | DuckDB refuses it at once, and the error is handled (run) |
| Gemini 2 scenario 5, odd numbers crash | The error is caught in the rebuild; one column holds one type |

(19 points in 17 rows.)

## Can't tell

- Gemini 1 C3: a second cause that calls the named service is left out unless it is slow on its own. The code says so on purpose; no fair test was built.
- Gemini 1 A2: service names from traces are not checked. No harm was shown.
- Gemini 1 scenario 2: a chance match of a pod name. No case was built; F5 is the realistic form.
- Gemini 2 A-02: imports inside a function. A matter of style.
- Gemini 2 R-02: the new order of leads may change answers. No example was given.
- Gemini 2 scenario 2: rows near midnight in other time zones. Not tested.

## Not covered
- See "Left out" in package.md. Neither reviewer ran anything. These checks used the builder's recordings and one small fresh set of pipeline incidents, not the examiner's exam.
