# Findings on a7b515a (round 7), my own checks

**Not sent to ChatGPT or Gemini yet: one critical fault is open, U1.** It needs an answer in builder-answer.md, here, with a new version. No Make credits used.
72 patches applied on a fresh copy of f62ff8f, tree b6dd04b4705494223162be6c54355bd42cf359ba. All cases are simulated and few: they show that a fault exists, not how often it happens.
"Critical" = a wrong cause at MEDIUM or HIGH, or a real incident closed as fine.

## Round 6's findings
| | Round 6 | Round 7 | |
|---|---|---|---|
| T1, another part missing on an earlier day | closed as fine 8 of 8 | 0 of 8 | fixed |
| T1, a second text column first | 8 of 8 | 0 of 8 | fixed |
| T1, ENUM column / whole-number code | 8 of 8 / 8 of 8 | 0 of 8 / 0 of 8 | fixed |
| **T1, the same double fault in two other forms** | 8 of 8 | 8 of 8 | **open, see U1** |
| T2, harmless change 2 to 9 minutes after the start | MEDIUM in 3 of 9 | LOW in 3 of 9, never MEDIUM; the same at 5, 20 and 60 seconds | fixed at MEDIUM |
| T3, server's own access change, caller blamed | caller 27 of 45 | the server's change 45 of 45, forged line included | fixed |
| T4, repeated id, host or word | MEDIUM in 23 of 27 alone | never above LOW; beside the guilty change the guilty one is named 27 of 27 | fixed |
| T5, honest move of sales | names a job 7 of 8 | 0 of 8 | fixed |
| T6 address shown, T7 job tables dropped | yes | no | fixed |
| Net-zero day, empty root_summary | yes | no | fixed |

## Critical

### U1. The hidden double fault is still closed as fine when the lost part isn't lost entirely, or was missing once before
- **Where:** parts.py `parts_disagree`: `gone = sorted(always - set(today))`, and `_made_up` runs only for `gone`.
- **What happens:** one part's rows are lost and another part's amounts are inflated by as much, so report and ledger agree. Closed as FALSE_ALARM, HIGH, when:

| | 3 earlier days in the table | 10 earlier days |
|---|---|---|
| 90% of the part's rows are lost, not all (cancel_most) | 8 of 8 closed | 2 of 8 closed |
| The lost part itself had no rows on one earlier day (cancel_selfgap) | 8 of 8 closed | 8 of 8 closed |

- **Why:** a part counts as gone only when it has no rows at all today and had some on every earlier day. The share check that could see the rest needs 7 days, and a gap day widens its limits.
- **Not new:** public main, round 3b and round 6 close these too (8 of 8 each). It is what is left of T1, whose fix lets *another* part be missing on an earlier day, not the lost one.
- **It can be caught:** tried in a copy (repro/tried_in_a_copy.patch): parts there on more than half of the earlier days that have under half of their lowest row count today are handed to
  `_made_up`, and only its proof (another part grew in amount but not in rows) counts. Closed as fine then: 1 of 8 in each kind with 3 days, 0 and 1 of 8 with 10 days. The 40 honest and calm
  days answer exactly as before. A sketch, not a reviewed fix.
- **Run:** make_push.py, honest_run.py, w_hist.py.

## Low, new in round 7
- **U2. A small part with one row a day that has none today turns a healthy day into "can't confirm"**, 8 of 8; round 6 closed them. More columns are looked at now, so this will happen more often.
  Honest, but noisy: a part that is usually under a few percent of the rows could be left out unless `_made_up` proves something.
- **U3. The new access words make a harmless change look able to cause a refusal.** The caller's key is wrong and the refusing service had "Update the log retention policy", "Restrict the report
  page to 50 rows" or "Show the grant badge" 5 minutes before: that change is named in 1 of 3 outages, at LOW. In that outage round 6 named the service, which was wrong as well. Only 3 such outages here.

## Checked, no fault found
- Eight extra text columns with random values on a healthy day: closed as fine 8 of 8. The 40 honest and calm days of seed 77101: no job named.
- S1, R1, R3, F1, F2, F4: the same answers as round 6. 44 data incidents: 36 of 36 faults right, 8 of 8 false alarms closed.
- The version's own tests: 817 passed. None of them catches U1.

## Not covered
- The outside audits. When U1 is dealt with, both get what is new since round 6 (about 43 KB of diff at most), not everything again.
- `_made_up_elsewhere` (two faults in two tables), the page and the result file were read, not tested. The larger honest set (seed 881) was not finished.

# The outside reviewers' 9 points, checked (added 28 Dec 2026, about 15:20 IST)

Tried with repro/w_claims.py on this version's own code. Result: 2 true (1 medium, 1 low), 6 wrong, 1 a matter of design. No new critical fault.

| | Who | Claim | Checked | Mark |
|---|---|---|---|---|
| G1 | ChatGPT | One column named job..., batch... or exit... makes `_readings_shaped` refuse a readings table (medium) | ('job_queue_depth','cpu_pct'), ('jobs_cpu',...), ('batcher_cpu',...), ('exiter_cpu',...) are all refused | **confirmed by running** |
| R1 | ChatGPT | `_the_change` drops a change made after the estimated start when any warning came before it, also an unrelated one (medium) | Change at +2 minutes whose new host the later errors repeat: named with no line before it, dropped with one "cache warmup took 900 ms" before it. Only a LOW lead is lost, so low. Comparing the kind of failure (`failures`) of the earlier lines would keep T2 closed | **confirmed by running**, low |
| COR-01 | Gemini | `rebuild` raises and stops the whole run | A view that can't be parsed gives (None, "Parser Error ...") on all 5 tables tried; replay catches the database's errors | wrong |
| ARC-01 | Gemini | `_raw_parts` can be corrupted by threads or equal names | One case belongs to one run; two masked addresses keep two names | wrong |
| SEC-01 | Gemini | A part's name can break out of the IN list | Quotes are doubled; `x'); DROP TABLE t; --` stays a plain value and the table is there afterwards | wrong |
| GEN-01 | Gemini | Values around zero count as moved | Swings of 50 round zero: not moved, the earlier spread sets the limit. Only a part that was always exactly 0 moves at 0.02, and it still needs the amount to match | wrong |
| PER-01 | Gemini | Too many rebuilds | At most 6 for the days and 1 for each other table, each answered once and counted in the query budget | wrong |
| REG-01 | Gemini | True changes are marked weak | That is the rule: a repeated value alone never makes it sure. No example given | by design |
| NFS-01 | Gemini | An empty second name in the summary | `second` is a table the case holds, or None; without one writer the text says "table:name" | wrong |
