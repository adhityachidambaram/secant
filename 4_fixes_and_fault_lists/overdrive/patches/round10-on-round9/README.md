# The gap fixer's patches for round 10, on round 9

- **Applies to:** round 9 (11ffdfb3), all fourteen in order with `git am`. Checked on a fresh copy.
- **Replaces** the folders ledger-in-cents, step-without-a-query, which-number and many-faults, which were made against round 8. report-as-csv and edits-side-by-side are already in round 9.
- Nothing in frontend/ or web/ is touched. The style check passes.
- **Whole suite with all fourteen:** 1,090 pass, 1 is skipped (round 9 alone: 987 and 1). With only the first eight: 1,023 and 1.
- **Two old tests changed on purpose:** test_bundle_formats.py expected a raw counter (now how fast it rose), and test_agent_safety.py knew only VERIFIED (now also ESTIMATED).

| Patch | What it does | Its figures |
|---|---|---|
| 1 | A ledger kept in cents or thousands is read in the report's unit | ../ledger-in-cents/README.md |
| 2, 3, 4 | A step without a stored query no longer clears the change before it; every repair says how far it was checked | ../step-without-a-query/README.md |
| 5 | Finds which number of a report the alert means | ../which-number/README.md |
| 6 | Four to ten faults at once, faults that only show together, and "this part is still open" | ../many-faults/README.md |
| 7 | Ledgers with several rows a day, and two ledgers that disagree (auditor's A5 and S7) | below |
| 8 | Limits on what a file may unpack to, and every kind of file read first (S1 to S4) | below |
| 9 | Failures written as words, readings that differ in a label, counters (A6, A7, B6, B7) | below |
| 10 | Day or month first, and clocks named IST or PST (A8) | below |
| 11 | Numbers with units, and long logs (A9, B8) | below |
| 12 | Copies that have changed since the night, and stand-ins for lost rows (the examiner's fidelity heading) | below |
| 13 | Doubled rows or a wrong unit beside faulty edits (several faults) | below |
| 14 | Days with dozens of edits (B4) | below |

## Patches 1 to 6 together, on fresh held-back cases (seeds 9100 on)

| Cases | Round 9 right | With the eight |
|---|--:|--:|
| 1, 2, 4, 6 or 8 faults, with 0 or 2 agreed edits | 10 of 30 | 29 of 30 |
| Pairs that act together, with 0 or 5 agreed edits | 10 of 36 | 36 of 36 |
| Sure, but wrong or not complete, in both | 8 | 0 |

## Patch 7: the reference number

- Several rows a day (by region, shop, channel) are added up. A row called "total" stands for the day. A final number replaces a provisional one.
- Amounts in several currencies are not added up: there is no reference then, and the answer says so.
- Two files that disagree about the day:
  - A file that never agreed with the report on earlier days, when another one did, is left out.
  - The one that the alert itself states is taken.
  - Otherwise none is used. The answer names both numbers and says to ask finance. Such a day is never closed as fine.
- **Files:** ingest/anything/references.py (new), assemble.py, measurements.py, tests/test_references.py.

| Nine ways of keeping a ledger, held-back (seeds 9000 to 9003) | Round 9 | With the patch |
|---|--:|--:|
| The reference is right, or rightly left out | 28 of 72 | 72 of 72 |
| Healthy days on which something is blamed | 5 of 36 | 1 of 36 (LOW) |

## Patch 8: files that never finish loading

| The auditor's file | Round 9 | With the patch |
|---|---|---|
| Two YAML files under 1 KB that name themselves over and over | still running after 60 s | 2.5 s each, set aside and named |
| A zip with 190 MB of JSON | still running after 60 s | 3.8 s, set aside and named |
| A 28 MB .gz that unpacks to 4 GB | still running after 100 s (auditor's run) | 96 s on a busy computer, read up to 1 GB, and said so |
| 12 zips of 150 MB inside a zip | 74 s, 1,795 MB (auditor's run) | 21 s, 389 MB |
| An Avro file of 20 records of 50 MB | 5.9 s, 1,134 MB (auditor's run) | 3.2 s, 428 MB |
| 3,006 files | the runs and the query can be left out | the few files of each kind are read first, and it says what was left out |

- **Still open:** one JSON file of just under 50 MB still takes about half a minute and 850 MB (the auditor's figures; not run again).
- **What it costs:** of a real log that unpacks to more than 1 GB, the part after that isn't read. The answer says so.
- **Files:** ingest/anything/sources.py, stream.py, tests/test_bounded_reading.py.

## Patch 9: failures, labels and counters

- A request whose status is a word (ERROR, UNAVAILABLE, DEADLINE_EXCEEDED) counts as failed. So does one marked as an error whose reply said 200.
- Series that differ only in a label are added up, and the failed ones stand beside them as errors.
- A counter is read by how fast it rises. A restart is no fall. A histogram gives the mean time.
- **Files:** ingest/anything/spans.py, series.py (new), tests/test_series_and_status.py.

| Outages held-back (seeds 9000 to 9005, 6 of each kind) | Round 9 names the right service | With the patch |
|---|--:|--:|
| Status a number (control) | 6 | 6 |
| Status a word | 4 | 6 |
| Error mark, reply 200 | 5 | 6 |
| Counters by code | 0 | 6 |
| Counters by code and path, two pods | 0 | 6 |
| Histogram gets slow | 4 | 6 |
| Counters, nothing wrong: nothing named | 6 | 6 |

All of them stay LOW.

## Patch 10: dates and clocks

- One date after the 12th shows how a file writes all its dates. When none does, 03/04/2026 is read as March 4 as before, and that is written down.
- IST, PST and other clock names are read in a log line as in a field. IST is taken as India's and CST as the American one.
- **Files:** ingest/anything/times.py, sources.py, assemble.py, tests/test_clocks_and_dates.py.
- **Exports written day first, held-back:** the ledger's days are read right in 10 of 10, in round 9 in 0 of 10. Month first: 10 of 10 in both.

## Patch 11: units and long logs

- 3GB is more than 512MB, 250ms less than 1.2s, 12,5 is twelve and a half, (500) is minus 500. "5m" and "5B" can mean two things and stay as they were.
- Of a log with more than 5,000 lines some of every kind are kept, before and after the start, and a kept line counts for the ones left out.
- Only unit tests, no held-back incidents. The auditor's long log gives the same answer as before (a job named at LOW).
- **Files:** ingest/anything/meaning.py, lines.py, assemble.py, tests/test_units_and_long_logs.py.

## Patch 12: when the copy isn't the night's any more

- **Start from what still stands:** when the first tables have changed since, the tables that later steps wrote that night are used instead. Later edits can then be proven again.
- **Nothing is cleared by a replay that proves nothing,** and the open points say that the copy has changed.
- **Rows of other days in place of lost ones:** the statement about the total has the status ESTIMATED and says so in words. It was VERIFIED before.
- **Files:** replay.py, undo.py, case.py, decide.py, claims.py, schemas/court_package.py, one word in agent/gate.py, tests/test_a_copy_that_moved_on.py.
- **For Priya's page:** a statement can now have the status ESTIMATED besides VERIFIED and UNVERIFIED. I haven't changed frontend/.

| Held-back (seeds 9000 to 9004), rates, rows or a table changed since, 40 cases | Round 9 | With the thirteen |
|---|--:|--:|
| Exactly the guilty changes named | 6 | 32 |
| The guilty change cleared | 32 | 0 |
| Something innocent named | 33 | 4 (all LOW) |
| ... while sure | 4 | 0 |

With two edits before the changed table none of the 5 cases is right: nothing tells the two apart.

## Patch 13: damage in a table beside faulty edits

- A table that can be put right to the row (doubles taken out, a unit corrected) joins the wide search and counts as part of the proof.
- **Files:** repair.py, decide.py, tests/test_many_faults.py.

| Held-back nights with 2, 3, 5, 7 or 10 faults (seeds 9000 to 9003), balance of found and wrongly named, 1 is best | Round 9 | With the thirteen |
|---|--:|--:|
| Only faulty edits (20 nights) | 0.52 | 0.93 |
| Edits and damaged tables (20 nights) | 0.44 | 0.45 |
| All named and nothing else, of 40 | 11 | 22 |

- **Still open:** rows that are lost for good, or a rate table that was wrong when it was loaded, can't be put right to the cent. The edits beside them then can't be told apart by the total, and only the loader is named.

## Patch 14: days with dozens of edits

- From 25 edits on that move the total, the groups near the ledger are picked and replayed instead of listing all of them.
- To the cent means two cents now. With patch 6 alone, a miss of 13 cents on 31,519 still passed.
- When several leads are open, the one that the likeliest repairs need is named first.
- **Files:** repair.py, decide.py, tests/test_many_edits.py.

| Held-back (seeds 9001, 9002) | Round 9 | With the fourteen |
|---|--:|--:|
| One faulty edit among 40, 80 or 150: named first | 0 of 6 | 6 of 6 (LOW) |
| Two among 40 or 80: one of the two is named | 0 of 4 | 4 of 4 (LOW) |
| Slowest | stopped after 100 s | 33 s |

- 32 more nights with 6 to 9 agreed edits, half of them with a hidden cause: one wrong name while sure, at MEDIUM, on a night with no fault at all.

All cases are made up, mostly by me, and the examiner hasn't marked any of this.
