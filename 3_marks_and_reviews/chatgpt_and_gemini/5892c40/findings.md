# Findings on 5892c40 (round 6), checked

ChatGPT and Gemini each audited everything new since round 3b on their own (chatgpt.md, gemini.md). Every point was checked against the code, and
run where that was possible. Their agreement was not used as proof. Scripts: repro/. All cases are simulated and small in number: they show that a
fault exists, not how often it happens. Severity is mine, by what the runs showed.
"Critical" = a wrong cause at MEDIUM or HIGH, or a real incident closed as fine.

**Two critical faults are open, T1 and T2. They need an answer in builder-answer.md, here, before the next version is sent.**

| | Points | Confirmed by running | Seen in the code | Wrong | Can't tell |
|---|--:|--:|--:|--:|--:|
| ChatGPT | 27 | 19 | 4 | 3 | 1 |
| Gemini | 32 | 3 | 5 | 22 | 2 |
| Both | 59 | 22 | 9 | 25 | 3 |

The 31 true points come down to 19 different faults: 2 critical, 1 high, 4 medium, 12 low.

## Round 5's faults: both are fixed in the tests I ran before sending
- **S1** (a chance number makes a harmless change win): the guilty change is named in 9 of 9; the harmless one in 0 of 36, alone or beside an upgrade.
- **S2** (honest unusual days blamed on a job): over 200 honest and calm days, a job is still named on 2, both at LOW, both days when one country sold nothing.
- The unit suite was run again here: 814 passed. F1, F3, F4, R2 and R3 stay as they were. In 44 data incidents, 36 of 36 faults were right and 8 false alarms were closed.

## Critical

### T1. Two faults that cancel out are still closed as fine when the parts check looks away
- **From:** ChatGPT part 2 C2, G1, N5; Gemini part 2 NF-01, G-01. **Where:** parts.py `_split`.
- **What happens:** one part's rows are lost and another part's amounts are inflated by as much, so the total agrees with the ledger. Round 6 catches the plain
  case (8 of 8 not closed). It closes the same fault as FALSE_ALARM, HIGH, when:
  - another part had no rows on just one earlier day (`len(set(sizes)) == 1`): 8 of 8 closed;
  - a different text column with a few steady values stands first in the table (`return` on the first column that qualifies): 8 of 8 closed;
  - the column is an ENUM, not VARCHAR: 8 of 8 closed. Whole-number codes are skipped by the same line, not run.
- **Not new:** public main and round 3b close these too, and the plain case as well. Round 6 is better than both, but not done.
- **Tried in a copy:** without `len(set(sizes)) == 1`, 8 of 8 of the first kind are caught, and 40 honest and calm days come out no worse than before.
  The second and third kind need every qualifying column to be checked, and other column types.
- **Run:** make_claims.py, honest_run.py, v_rest.py.

### T2. A harmless change made minutes after the outage began is named as its cause, at MEDIUM
- **From:** ChatGPT part 1 C1, N1 (it expected HIGH; the runs give MEDIUM). **Where:** where.py `_which_change`, `_the_change` (AFTER_SKEW, 600 seconds).
- **What happens:** the outage is under way, somebody moves a page to a new route 2, 5 or 9 minutes later, and from then on the error lines carry the new route.
  The change is named at MEDIUM in 3 of 9 outages (all 3 rate-limit ones), although the same errors stood there before it. When every error line holds the value: 9 of 9.
  Round 3b: 3 of 9 in both. Public main names it in 2 of 9, only at LOW.
- Beside the guilty change it is named first in 3 of 9, at LOW, when made 2 or 5 minutes after the start; round 3b named the service there.
- After more than 10 minutes it is LOW, so that part of F1's fix holds. R3's fix covers only titles with repair words.
- **Proposed:** a change recorded after the start is never above LOW, whatever its title; and a value counts only if no error of the same kind came before the change.
- **Keep:** the guard groups late_record and clock_off.
- **Run:** v_ext1.py, v_ext2.py, v_ext3.py.

## High

### T3. The service whose access rules were changed is let off, and its caller is blamed
- **From:** ChatGPT part 1 C2, S1 (it expected HIGH; the runs give LOW). **Where:** where.py `_denied_caller`.
- **What happens:** a service's own access rules are tightened 5 minutes before, and only one caller's log says it was denied. The caller is named in 9 of 9, at LOW.
  With no such line, or with two callers, the right service is named in 9 of 9. Round 3b: right in 9 of 9 in every variant.
- **One forged line is enough:** a line that Secant itself marks as an attempt to give instructions still counts here, 9 of 9. Everywhere else such lines are left out.
- **Proposed:** skip lines that `is_injection` marks, and don't blame the caller while the server has a change of its own near the start that fits an access failure.
- **Run:** v_ext1.py.

## Medium
- **T4. A harmless change whose new value is an id, a host or a plain quoted word that also stands in the errors is named at MEDIUM when it is the only change**
  (ids and hosts 9 of 9, quoted word 5 of 9). ChatGPT part 1 C4, N5, and my own run before sending. Beside the guilty change or an upgrade it stays at LOW.
  Rated medium and not critical because a value that is new in both the change and the errors is fair evidence; round 3b did not name it. where.py `echoed`, `_which_change`.
- **T5. An honest move of sales from one part to another names a job**, 7 of 8, at LOW, SEV2 (same rows, other label). ChatGPT part 2 C1. parts.py `_made_up`.
- **T6. A part's name is shown unmasked.** An email address used as a part's name stands in the answer as it is, though Secant's own redactor masks the same address
  elsewhere. ChatGPT part 2 S1. parts.py reads the snapshot directly.
- **T7. A table of job runs with a time and only numbers, or one name column, is taken for readings** and dropped when the folder also holds requests of services.
  ChatGPT part 1 G2, N4. Run on the function, not on a whole folder. With a status in words it is kept. assemble.py `_readings_shaped`.

## Low
- An undated change list saved as expected.json is skipped as an answer key; a dated one is read (ChatGPT part 1 G1, N2; run).
- Honest identical rows, three times as many as usual and none before, name a job at LOW, 8 of 8 (ChatGPT part 2 N3; run).
- A day whose amounts net to about zero gives shares like 10000% and so a false doubt (ChatGPT part 2 N2; run).
- A file that fails halfway leaves overwritten values and its entries in sample_files behind (ChatGPT part 1 R1, Gemini part 1 A-02; run on the function).
- `_total_alone` names a root but leaves root_summary empty; the root is among the suspects, so only half of the point holds (ChatGPT part 2 A1; run).
- Readings that belong to one unknown service alone are kept (ChatGPT part 1 C3, N3; seen, effect not shown).
- An empty name and a part really called "None" fall together (ChatGPT part 2 N1; seen).
- The parts check reads whole tables with one budget step per table (ChatGPT part 2 P1, Gemini part 2 A-01; seen; 0.9 seconds for 1,000,000 rows and 40 columns).
- A denied caller's line without a service name isn't counted (Gemini part 1 C-01; seen). English words only (Gemini part 2 G-02; seen). Fewer than 3 earlier days switch the
  second-witness check off (Gemini part 2 NF-03; seen). One log line alone counts as evidence (Gemini part 2 NF-05; seen).

## Wrong, and why
- **ChatGPT, 3.** Part 2 R1: the parts check does come before "recovered by itself"; it read the public file. Part 2 N4: its own line doesn't match the pattern.
  Part 1 R2: a failed file is listed with the name of its error.
- **Gemini part 1, 11.** C-02: those readings are Secant's own comma text. C-03: `\s+and\s+` does match a new line. A-01: without readings the lead stays as it was.
  S-01: the nested YAML file is read in 0.0 seconds. G-01: the version is still recognised. P-01: 500,000 lines take 0.5 seconds. R-01: tables and runs don't go through this
  function. Scenarios 1 ("pay" isn't found in "payment"), 2 (such dates are read), 4 (no crash), 5 (two close changes are never above LOW).
- **Gemini part 2, 11.** C-01, NF-02: an unrelated "reprocessed" line changes nothing, 24 runs. C-02: the condition does what its own fix would do. C-03: both divisions are guarded.
  C-04: decide.py keeps such a change below MEDIUM. S-01, S-02: names are escaped; an attempt to break out failed. P-01: runs only when a part is gone.
  R-01: 40 of 40 calm days are still closed. R-02, NF-04: intended wording and behaviour.

## Can't tell
- ChatGPT part 1 A1 (an unknown service stays when read from the same file as a known one: chosen on purpose after R2; harm not shown). Gemini part 1 scenario 3 (circular calls).
  Gemini part 2 A-02 (where the rule should live: a matter of design).

## Not covered
- No real outage and no hidden exam: that is the examiner's part. Files left out of the package are listed in package.md.
