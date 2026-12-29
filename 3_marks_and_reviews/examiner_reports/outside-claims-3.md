# GPT and Gemini claims on telemetry.py, signs.py, health.py and the new code of round 3b

Tested 28 December 2026 on main (eca814e) and round 3b (2e70cb9), with the examiner's own cases and a control beside each. The counts show that a weakness is real, not how often it happens in life. None of these cases counts for the grade.

**Result:** seven confirmed, five confirmed in part, none disproved. Main and round 3b give the same answers on claims 1 to 9.

| # | Claim | Verdict | What happened |
|---|---|---|---|
| 1 | order_by_rule: a small service's large rise is dropped when a big neighbour moves | Confirmed | No name in 8 of 8. Control: right in 8 of 8. With a quiet neighbour, right in 7 of 8 |
| 2 | split_name: a measure name with an underscore is misread | Confirmed | No name in 8 of 8. Control: right in 8 of 8 |
| 3 | A single measure that goes blank is no sign | Confirmed | Its caller blamed in 8 of 8, at LOW. Control: right in 8 of 8 |
| 4 | may_be_certain: a waiting caller can be named with certainty | Confirmed in part | Caller blamed in 9 of 32, but never with certainty. Control: 0 of 32 |
| 5 | A heavily asked service has its own memory growth dropped | Confirmed, narrow | The asker blamed in 8 of 8, at LOW. When the service also logs errors, right in 8 of 8 |
| 6 | join_fanout: an old duplicate counts as today's | Confirmed in part | The table was called abnormal in 4 of 4, but no final answer changed |
| 7 | level: a short history reads as "normal", not "unsure" | Confirmed in part | "Normal" where a full history saw a fault, in 1 of 4. The final answers were as good as the control's |
| 8 | _passed_on: an input is blamed because it moved along | Confirmed in part | A healthy input blamed in 2 of 4, at MEDIUM. The reason was its own low count, not the step claimed |
| 9 | replayed_share: one earlier day makes every repeat look new | Confirmed | A table that always repeats was called replayed in 4 of 4. The final answer was wrong in 3 of 4, through another table |
| 10 | mechanism: a title decides what a change did | Confirmed | Guilty change with a vague or misleading title named in 0 of 64. A harmless one whose title fits blamed in 18 of 24, always LOW |
| 11 | Two changes that could both do it confuse the answer | Confirmed in part | The rival is never blamed (0 of 32), but the guilty one is named in only 10 of 32 |
| 12 | ledger_in_doubt calms people when the report is wrong | Confirmed | "No active incident" on 27 of 36 days with a wrong report |

Claims 10 to 12 are about code that only round 3b has. Main's results are in report-5.md.

## The weakness and the principle

**12. Reassurance needs more proof than an accusation.** If the ledger is odd, that doesn't make the report right. A log that says work was skipped or done twice must be explained before anyone is told that nothing is wrong.

**10 and 11. The title is the weakest witness.** People write titles in a hurry. The recorded old and new value, and errors that repeat that value, say more. A sentence about looks or tests doesn't prove that a change is harmless.

**2. A name that can't be read is an unknown, not a zero.** When a measure can't be placed, say so and keep its movement.

**1. Compare each service with its own past first.** Size matters only when two services are compared, and then relative to what is usual for each.

**3. Silence is a sign when the rest still speaks.** A measure that stops while its neighbours go on is a change like any other.

**5. Heavy demand explains only what demand can cause.** Memory that keeps growing after the load falls isn't explained by it.

**9 and 7. One day isn't a history.** With one earlier day, a "healthy range" has no width, so any ordinary day falls outside it. That led to more wrong answers than the repeat check itself. The honest answer is "too little history".

**8. A quiet day upstream can be real.** A low count is a fault only if something says that rows are missing.

**4. Waiting longest isn't causing.** The caller always waits at least as long as the one it calls.

**6. Count duplicates among the rows that today's result used.**

## Order by harm

12, then 10 with 11, then 2, 1, 3, 9 with 7, 8, 4, 5, 6.

## Tally of all outside claims so far

44 claims: 24 confirmed, 6 confirmed in part, 10 disproved, 4 unclear.

The review desk's five findings on round 3b are judged in report-6.md. With them: 48 claims, 26 confirmed, 8 in part, 10 disproved, 4 unclear.
