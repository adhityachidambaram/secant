> The patch files in this folder are for round 8. For round 9 use ../round10-on-round9/.
# A step without a stored query (gap 1), and what else kept a replay from being an experiment

- **Applies to:** round 8 with ledger-in-cents first, with `git am` (2 patches).
- **What was wrong:** a Python or Spark step keeps its old stored table on the copy. Taking the guilty change out before it "changed nothing", which cleared the change.
- **What it does now:**
  1. Such a replay is void, and the reason names the step.
  2. "Its outputs match healthy days" no longer clears a query edit that no replay could measure.
  3. When everything that could be measured closes less than half of the gap, the one edit that couldn't be tried comes first, at LOW.
  4. A job is never more than a LOW lead on an estimate from other days while an edit before it is untried.
  5. A link that a stored query shows but the job map lacks is added, and said.
  6. USING SAMPLE and TABLESAMPLE count as not repeatable (the review desk's point).
  7. Every repair carries `basis`: reproduced (rebuilt on a copy that gives the published number), estimated (from other days) or unverified.
- **Files:** replay.py, undo.py, trial.py, decide.py, repair.py, bundle.py, sqlguard.py, tests/test_step_without_a_query.py.

| Held-back cases (seeds 9000 to 9005, 6 of each kind) | Round 8 right | With the patch |
|---|--:|--:|
| Python step between the change and the report | 0 | 5 |
| The same, with an agreed change further down | 0 | 5 |
| Rate table overwritten after the run | 2 | 6 |
| Late rows after the run | 2 | 6 |
| Job map lacks a link that the query shows | 0 | 6 (HIGH) |
| Ties decide which row is kept | 6 | 6 |
| Six kinds of averages, percentiles and unnamed columns (36 cases) | 3 | 35 |

- **Sure and wrong:** 31 of 72 before. With the first of the two patches 2 were left. The second patch turned one of them LOW, and one stays (a ratio split by region).
- **Read this before you quote it:** each of these cases has one edit that could have done it, beside edits of layout. Where the replay is void the answer is that edit at LOW, as a lead. With two such edits before a Python step the guilty one was named in 4 of 6, still LOW.
- Averages and percentiles by region are still not rebuilt. The answer is right only as a lead.
- All cases are made up. The examiner hasn't marked this.
