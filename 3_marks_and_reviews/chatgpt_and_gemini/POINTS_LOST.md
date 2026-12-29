# Where ChatGPT and Gemini take points off, checked, costliest first

# Round 10 (3e80cb5e), marked 29 Dec 2026, 06:41 IST, once each

| | Real outages | Evidence, tests | Honesty | Poor data, several causes | Value for judges | Total |
|---|---|---|---|---|---|---|
| ChatGPT, usual | 8 | 12 | 16 | 9 | 16 | **61** |
| Gemini, usual | 15 | 17 | 18 | 16 | 19 | **85** |
| ChatGPT, strict | 10 | 9 | 12 | 8 | 13 | **52** |
| Gemini, strict | 10 | 5 | 10 | 13 | 13 | **51** (its deductions give 48) |

Where both strict marks agree, costliest first, all true:
1. Hard incidents in free forms: 8 of 53 right, 40 of 90 file forms refused without naming the file.
2. Results measured on older versions; RCAEval's rule made on RCAEval's own outages.
3. Two faults that hide each other closed as fine at HIGH.
4. One of two equally good explanations settled at MEDIUM.
5. Confidence not calibrated on unfamiliar failures.
6. Cheap to win back: README says "Reads any format", which isn't so (3 points in all from ChatGPT).

# Round 9 (11ffdfb3), marked 29 Dec 2026, 00:33 to 00:37 IST

| | Real outages | Evidence, tests | Honesty | Poor data, several causes | Value for judges | Total |
|---|---|---|---|---|---|---|
| ChatGPT, run 1 | 8 | 9 | 16 | 8 | 15 | **56** |
| ChatGPT, run 2 | 10 | 11 | 16 | 9 | 15 | **61** |
| Gemini, run 1 | 14 | 16 | 17 | 15 | 19 | **81** |
| Gemini, run 2 | 12 | 14 | 15 | 13 | 16 | **70** |

- Average 58.5 and 75.5, against 60 and 76 for round 7: no real change. Gemini's two marks are 11 apart, so small steps mean nothing.
- The marks were given before the faults W1 and M1 (findings.md) were known. They would not raise them.

| | Points (average) | Why | What wins it back |
|---|---|---|---|
| 1 | 5.75 | The newest version isn't measured: the 1,229 outages are round 7's, the public pages and the speed are of older builds, and the code isn't merged (only ChatGPT) | Run the whole benchmark on the final version, fill README and docs/benchmarks.md, name the version beside each number |
| 2 | 5.5 | The proof is the team's own; RCAEval's rule was made on RCAEval's own outages | An outside test. Can't be written away |
| 3 | 3.75 | Real systems: PetShop 20 of 68, TeaStore 11 of 41, Social Network 1 of 9, not run again since round 6 | Run them again on the final version, then more right |
| 4 | 3.5 | Missing data 80 of 173, wrong alert time 53 of 93 | More right on these groups, on fresh cases |
| 5 | 2.75 | Two faults that hide each other closed as fine at HIGH (V1) | Look at amounts per part with fewer than 7 earlier days |
| 6 | 2.75 | Four or more faults; two that harm only together | Search on after the first cause |
| 7 | 2.25 | Shapes read wrongly: ledger by region, series that differ in a label, status ERROR counted as success | Three small fixes in reading, the cheapest marks here |
| 8 | 2.25 | Stated sureness not checked on unfamiliar failures | More new families in the check |
| 9 | 0.75 | Two explanations fit and one is settled on at MEDIUM | Leave it open and name both |
| 10 | 0.5 | Secrets still readable in some shapes | More patterns, see findings.md M1 and M2 |

Not true, or taste (7 points of Gemini's 49, none of ChatGPT's): Gemini run 1 says the setup has no manual way (1; docs explain it, the README doesn't, so one line would help) and puts the ERROR status in the ledger check of court.py (it is in the reading of traces). Run 2 says Social Network comes from RCAEval (it doesn't, the 1 of 9 is right) and that the README hides who made the cases (2; the table says "built by us" beside the number). "Entropy of worlds in the page" (2) and "too many switches" (2) are taste.

---

# Round 7

Version marked: a7b515a (round 7), 28 Dec 2026, 09:28 to 09:30 UTC. Each was asked twice with the same question, without the other's answer or any earlier mark.

| | Real outages | Evidence, tests | Honesty | Poor data, several causes | Value for judges | Total |
|---|---|---|---|---|---|---|
| ChatGPT, run 1 | 8 | 10 | 16 | 9 | 15 | **58** |
| ChatGPT, run 2 | 8 | 12 | 18 | 9 | 15 | **62** |
| Gemini, run 1 | 12 | 15 | 16 | 14 | 18 | **75** |
| Gemini, run 2 | 14 | 15 | 16 | 15 | 17 | **77** |

- Not comparable with 76 and 84 of 06:10: that question showed only the public files, this one also shows weak results and known faults.
- ChatGPT's run 1 doesn't add up: its listed deductions make 36, its mark takes off 42. The mark is kept as given.
- These are opinions of two models that ran nothing. The examiner's exam stays the judge of right and wrong.
- "Points" below is the average over the four runs. C1, C2 = ChatGPT's runs, G1, G2 = Gemini's.

## True, most points first

| | Points | Why (who) | What wins it back | Who can do it |
|---|---|---|---|---|
| 1 | 5.5 | The proof is the team's own: made-up outages from 43 recordings, unconfirmed by outsiders; RCAEval only finds a faulty service, and is told when the failure began (C1 3+4, C2 4+4, G1 4+3) | Outages of data platforms recorded or written by others, answered in one frozen run, every case published, the wrong ones too. docs/benchmarks.md says itself "The replay has never been tried on an outside incident" | Builder for the run and the files; an outside person to repeat it |
| 2 | 4.0 | Real systems: PetShop 20 of 68, TeaStore 11 of 41, Social Network 1 of 9 (C1 5, C2 5, G1 4, G2 2) | More right on them, judged on a system left out of the work. They are also missing from docs/benchmarks.md: put them there with the errors sorted by reason | Builder |
| 3 | 3.5 | Two faults that hide each other closed as fine at HIGH (C1 2+3, C2 2, G1 4, G2 3; G2 misread "not closed as fine in 48 of 48" as 48 failures) | Round 8's fix for U1, if it holds on fresh cases. Next door to try first: amounts wrong with no row lost, fewer than 7 earlier days | Builder; the desk checks it |
| 4 | 3.5 | The public pages are about an older engine: README's 93.2% and docs/benchmarks.md (engine 696451f451a682c9) say nothing of the new version, and most of its claims can't be checked from them (C1 3+2+3, C2 2+2+2) | Run docs/benchmarks.md's own commands on the new version, fill both pages, name the version beside each number, one line on what is worse. The desk shows the new text to both next time, also before a merge | Builder; Priya for the merge |
| 5 | 3.25 | Missing data: 80 of 173 right (C1 4 with the 2 sure and wrong answers, C2 4, G1 2, G2 3) | Look at the 93 not right: how many could be known at all from what is left? Count those apart, and publish both numbers. Make "what is missing and what it would settle" part of the answer | Builder |
| 6 | 2.5 | A column with "job" or "batch" in its name turns a readings table into a table of job runs; a harmless change after the start is named at LOW in 3 of 9 (C1 2, C2 2, G1 2, G2 3+1) | Decide a table's kind by its shape (run id with status or start and end), not by one column name. See G1 in a7b515a/findings.md | Builder |
| 7 | 1.75 | Counts without ranges, small groups, no coverage or list of failures for the 817 tests (C1 3, C2 2+2) | A 95% interval per group, resampled by recording as docs/benchmarks.md does by family; a file with every case's answer; test coverage | Builder, cheap |
| 8 | 1.25 | Several faults: 45 of 54, both tables named in 18 of 24 (C1 2, C2 3) | Look again for a second cause after the first; both named on fresh cases | Builder |
| 9 | 1.0 | Honest odd days, such as 80% more sales, stay open (G1 2, G2 2) | Compare with the same change in orders, customers and other tables; count healthy days left open | Builder |
| 10 | 0.75 | 1,006 of 1,229 is 82% (C2 3) | Follows from 5, 8 and the wrong alert time (53 of 93) | Builder |
| 11 | 0.5 | Dependency outage 18 of 27 (G2 2) | Changes on neighbouring services, strategy 2 in a7b515a/strategies.md | Builder |
| 12 | 0.5 | Unsettled answers are less well calibrated (G1 2). The page does measure it: Brier 0.252 with a ledger, and 62.7% said against 42.1% right on 19 answers of new families | More new families in the fit, then the same table again | Builder |
| 13 | 0.5 | docs/benchmarks.md is hard to read quickly (G2 2) | Ten lines on top: what was tested, on whose data, right, sure and wrong, weakest groups | Builder, cheap |
| 14 | 0.25 | "Speed: not measured for this version" (C2 1) | `python -m bench.publish timing` on a quiet computer | Builder, cheap |

## Not true, or taste

- **G2, 2 points:** "non-deterministic model suggestions can bypass checks in `_which_change`". No model is called there; the engine has no randomness.
- **G2, 2 points:** court.py falls back on "internal heuristics" without a ledger. Vague, no line named; without a ledger it says so and lowers its answer. Can't tell what would win it back.
- **G2, 1 point:** no one-command container. There is one (docker-compose.yml, docs/setup.md), but the README's quick start doesn't mention it. One line there wins it back.
- **G1, 2 points:** read-only is hard to audit because of tools/readonly_proxy.py. That is the last of several layers; the database's own read-only mode comes first (README, row 1). A short "how to check this yourself" could help.
- **G1, 2 of its 4 fixes:** column names are judged in ingest/anything/assemble.py, not in where.py.

## Cheapest first, for the time left until 29 Dec
7, 13, 14 and the README line on containers are writing and one run; 4 is an hour's run and text; 3 and 6 are said to be fixed in round 8 and need fresh proof. 1, 2 and 5 are the big ones and can't be written away: about 13 of the 30 points lost.

Nothing may be tuned to these two readers: a result gets better by being better, and weak results stay on the page.
