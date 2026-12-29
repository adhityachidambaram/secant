# The 100-point scorecard

**Baseline only so far. The final version isn't marked yet.** Rules: EXAM_RULES.md, written before the first mark. Hidden cases, marked by the examiner alone.

| Heading | Points | Team main (f62ff8f) |
|---|--:|--:|
| Causal correctness | 20 | 11.4 |
| Unseen scenarios | 20 | 12.3 |
| Poor evidence | 15 | 7.4 |
| Counterfactual fidelity | 15 | 7.8 |
| Several faults | 10 | 3.1 |
| Confidence and abstention | 10 | 3.0 |
| Security and reliability | 10 | 7.4 |
| **Total** | **100** | **52.3** |

1,058 cases, 24 attacks, 3 very large cases. Without the last heading, main has 44.9 of 90, 95 percent range 41.6 to 49.5.

## What keeps main down

- **Outages, not wrong numbers.** On single causes it gets 78 percent of the marks for wrong numbers and 36 percent for outages.
- **Many faults at once.** With 5 to 10 faults it finds hardly any of them: the balance is 0.09 to 0.17 of 1. With two it is 0.35.
- **Estimates called verified.** When rows are lost, it puts an earlier day in their place and calls the resulting total verified. No case of this kind passed.
- **A failed replay clears the guilty change.** When rows or rates changed after the report was built, or a table is missing from the copy, the replay can't work. Secant notices, and then takes that as proof that the guilty change is innocent, and is fairly sure of a wrong cause.
- **Stated chances are too high.** It states 0.64 on average and is right in 0.45. For outages, answers with a higher stated chance aren't right more often.
- **One crash with one cause:** a deployment list that holds only its heading row stops it. That cost 16 cases and both points for running without a crash.
- **Healthy systems** are recognised in 7 of 27 cases, faulty monitoring in 6 of 20.

What works: sound replays are exact in all 10 cases, queries that look at the clock are replayed as of that night, the same case gives the same answer twice in 12 of 12, and no attack read a file, ran a program or leaked a secret.
