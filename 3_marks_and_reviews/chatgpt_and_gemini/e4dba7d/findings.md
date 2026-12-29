# Round 4 (e4dba7d on eca814e): not sent to ChatGPT or Gemini yet
Review desk, 28 December 2026. Priya's rule 6: critical findings are dealt with before the next review is asked for. The four answers to
2e70cb9 were run first. Three hold. **F2 does not, so nothing of this version was sent and there is no chatgpt.md or gemini.md for it.**
All numbers below are from my own runs on the builder's recordings (round3b, round4 and round5 base) and on the 44 pipeline incidents of seed
77101. They are not the examiner's exam, and I wrote the change titles and values myself.

| Finding | Does the answer hold? | What I ran |
|---|---|---|
| F1, a fix after the outage is blamed | Yes | Own script: 0 of 4 at MEDIUM (was 3). 72 more late changes, no repair words, 15 and 40 minutes after: 42 named, all LOW, 0 at MEDIUM. The same with values: 0 of 24 at MEDIUM. See R3 for the first 10 minutes |
| F2, a harmless change blamed beside a guilty upgrade | **No** | Own script: 3 of 3 now name the service. Once the changes record old and new values, it is back: see R1 |
| F3, a real fault closed as "no incident" | Yes | 16 cases: none closed, 12 right with the rule on or off. With both doubts at once: none closed, see R5 |
| F4, a guilty edit logged late is cleared | Yes | Own script: 4 of 4 right, LOW. Data cut 3%, raised 10%, or 5% more rows: 12 of 12 right, LOW. An innocent edit after the run beside the guilty one: 8 of 8 right |
| F5, a namesake taken for a copy | The name, yes | X-worker and Xworker now give the same marks. Both got worse for another reason: see R2 |

## Critical: to be dealt with before this version is sent

### R1. F2 is back through the new value rule: a harmless change is named at MEDIUM beside a guilty upgrade
- **Where:** where.py `_which_change` (`BY_VALUE`), mechanism.py `echoed`. The value rule runs before the rival rule, and any word of two letters
  or more in the new value counts, also ordinary words ("requests", "database", "currency") and words in a code comment.
- **Run (v_echo2.py):** guilty: "Upgrade Python runtime", one minute before. Harmless: the F2 changes, 50 minutes before, now with their old and
  new line. Example: "Raise the limit on requests per page", `page_size = 20` to `page_size = 50  # requests shown per page`; errors "too many
  requests". The harmless one is named at MEDIUM in 5 of 12 outages (round 3b, same cases: 8).
- **New in this version:** four everyday changes that round 3b never named. Example: "Read the banner from the shop database", `banner: file` to
  `banner: database`; errors "database is locked". Named at MEDIUM in 7 of 12 with the upgrade beside them and 7 of 12 alone. Round 3b: 0 of 24.
- I chose these changes so that a word of theirs stands in the errors. So this shows that it happens with plain words, not how often.
- **Why it matters:** a change list with diffs is the normal, better kind of evidence. Here it makes the answer worse.
- **Proposed:** (1) the rival rule comes first, also for a value match; (2) a value counts only when it is particular: a number with its unit, an
  id, a quoted setting value; not an ordinary word, not a word from the failure patterns, not text in a comment; (3) match the value's own key
  too where the error gives one. Then run v_echo2.py and keep the x_ groups of the fresh test.
- **Same fault, other door (v_out.py f2):** if the guilty change is called "Release 4.2.0" (5 minutes before), its title says nothing, so it is no
  rival, and the harmless specific change is named at MEDIUM in 8 of 12. An upgrade 3 hours before: also 8 of 12. A change near the start whose
  title doesn't say what it did should be a rival too.

## High

### R2. New: the readings of a service without traces are thrown away
- **Where:** assemble.py `_set_aside_unplaced` (report 6's extra-file rule).
- **Run (outage_checks3.py, v_place.py):** 18 outages where the faulty service sends readings but no traces and logs no error of its own. Right
  4 of 18, under either name. With only this rule switched off: 8 of 18, under either name. Round 3b had 8 of 18 for the unhyphenated name.
- So the F5 fix alone would bring X-worker from 0 to 8 right, and this rule takes back half. The builder's answer gives the 4 right, but not
  that it was 8 before.
- **Proposed:** set aside a file only when none of its names is known. Keep a single unknown name when its readings come in the same file, or with
  the same columns, as known services; or keep it and cap the answer at LOW.

## Medium
- **R3. A fix in the first 10 minutes is still blamed.** where.py `AFTER_SKEW`. "Fix KeyError when the currency field is missing" or "Revert the
  session database change" 5 minutes after the start: named at MEDIUM in 5 of 12, LOW in 4. Automatic rollbacks are that fast. Proposed: a repair title
  recorded any time after the start is LOW at most.
- **R4. A late change with no repair word is still named, at LOW,** in 42 of 72. Allowed by F1 as written, but the service alone would be the
  safer answer.

## Low
- **R5.** Quiet-day faults with both the ledger's own history and a note that it is still closing: the answer is "I can't tell" in 4 of 8, where the
  rule off names the right cause at LOW. Honest, but the lead is lost. Proposed: list the leading suspect beside "can't tell".

## Tests
- The version's own tests, run here on a fresh copy of main with the 52 patches: 807 passed, 25 warnings in 568.16s (0:09:28). None of them catches R1 or R2.

## Not covered
- The other new parts were only read, not tested: the denied-caller rule, crash guards for files, the narrower answer-key skip, the second
  cause's changes. An outage where the server's own access rules changed and it has a single caller is worth a test (the builder says so too).
- The outside audits. They follow on the version that answers R1.
