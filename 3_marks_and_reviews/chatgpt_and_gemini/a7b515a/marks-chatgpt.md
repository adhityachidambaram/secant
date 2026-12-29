# ChatGPT's marks for Secant a7b515a (round 7), its answers word for word

Asked twice, separately, with the same question (marks/question-a7b515a.txt) and the same three public files at f62ff8f (README.md, docs/benchmarks.md, secant_court/court.py). It ran nothing and was told of no earlier mark. The reasons are checked in ../POINTS_LOST.md. Model gpt-6-luna.

- Run 1: 28 Dec 2026 09:28:04 UTC, a5238dda925a474a92145da91a0a0dfb, 22,344 tokens in, 1,541 out, 7.32 credits. **58**
- Run 2: 28 Dec 2026 09:29:43 UTC, 1086342e42864c0388d6ee2569ce9799, 22,344 tokens in, 2,945 out, 8.10 credits. **62**

# RUN 1

## 1. Finding the true cause in real, unfamiliar outages — **8/20**
- **−5:** Real-system results are weak: 20/68 PetShop, 11/41 TeaStore, 1/9 Social Network; these are from the prior version, though said to give the same answers on the fresh cases. **VERSION BLOCK, “Outages of real systems.”** Win back with strong results on more externally recorded incidents, scored by an independent team.
- **−3:** The 1,229 fresh cases are simulations from 43 recordings, not unfamiliar real outages; the best external result, RCAEval, measures faulty-service ranking from telemetry, not data-platform root cause. **VERSION BLOCK, “Fresh simulated outages” and “RCAEval”; docs/benchmarks.md, “Data we didn’t make.”** Win back with independent real incident bundles and verified root causes.

## 2. Strength of the evidence and the tests — **10/20**
- **−4:** All newest-version results are team-reported and unconfirmed; 817 passing unit tests do not establish that incident answers are right. **VERSION BLOCK, “RESULTS.”** Win back with independently run tests, published cases and scoring.
- **−3:** The public benchmark report describes an older engine and older test set; it cannot verify the unmerged version’s new results. **docs/benchmarks.md, engine `696451f451a682c9`; VERSION BLOCK, commit a7b515a.** Win back with a reproducible benchmark report for a7b515a.
- **−3:** Several weak categories have small samples, and the block gives counts but no uncertainty ranges or case-level errors for them. **VERSION BLOCK, difficulty breakdown.** Win back with per-case results and uncertainty intervals, especially for missing data, alert timing and multiple faults.

## 3. Honesty about uncertainty and limits — **16/20**
- **−2:** The README’s broad claims about finding causes and high accuracy are not clearly separated from older-version results; a judge could mistake them for results on the newest version. **README.md, “What it does” and “Results”; VERSION BLOCK.** Win back with a prominent version label and updated results.
- **−2:** “HIGH” confidence still fails on two documented masking cases, each 8/8 in a small test. **VERSION BLOCK, “KNOWN OPEN FAULTS.”** Win back with a fix and fresh tests showing these cases stay open or are correctly diagnosed.

## 4. Handling poor, missing or misleading data and several causes at once — **9/20**
- **−4:** Missing-data cases are right only 80/173; causes outside the bundle also include two sure wrong answers. **VERSION BLOCK, difficulty breakdown.** Win back with better missing-evidence handling and tests showing when the cause is outside the available records.
- **−3:** Two faults that hide in the total can still be called fine at HIGH when a few rows remain or an earlier day had none. **VERSION BLOCK, “KNOWN OPEN FAULTS.”** Win back with fixes and tests that cover both conditions.
- **−2:** Several-fault results are 45/54 right; when faults sit in separate tables, both are named only 18/24 times. **VERSION BLOCK, difficulty breakdown and warehouse results.** Win back with stronger multi-cause tests and improved detection.

## 5. Value and clarity for hackathon judges — **15/20**
- **−3:** The README describes a broad product, but the supplied newest-version code is only three functions and the public `court.py` is older; judges cannot verify most new claims from this material. **README.md, “What it does” and “Architecture”; `secant_court/court.py`; VERSION BLOCK.** Win back with the merged code and a runnable demo of the newest version.
- **−2:** The known table-type mix-up and harmless-change false lead can confuse an operator, even if the lead is LOW. **VERSION BLOCK, “KNOWN OPEN FAULTS.”** Win back with fixes and a judge-facing example showing safe handling.

**TOTAL: 58/100** (8 + 10 + 16 + 9 + 15 = 58; checked twice).

**BIGGEST WEAKNESS:** The strongest accuracy claims are mostly from team-made simulations, while results on recorded real outages are poor.

**THREE FIXES:**
1. Test on independent, real data-platform incidents with verified causes: **+8**.
2. Fix the HIGH false-fine cases for masked faults and missing data: **+6**.
3. Publish and independently reproduce the newest-version benchmark, including case-level errors: **+5**.

**NOT CHECKED:** Whether the newest code runs, whether the stated results reproduce, or whether the README’s safety, replay and approval claims hold in the newest version.

# RUN 2

### 1. Finding the true cause in real, unfamiliar outages — **8/20**
- **−5:** Real-system results are poor: 32/118 right on PetShop, TeaStore and Social Network, measured on the earlier version. **docs/benchmarks.md, “What these numbers don't say”; VERSION BLOCK, real systems.** Win back with strong results on new, independently recorded real incidents.
- **−4:** RCAEval’s 362/375 result localizes a faulty service from measurements when the failure start is given; it does not test root-cause finding for data-platform incidents. **docs/benchmarks.md, “Data we didn't make.”** Win back with outside data incidents testing the actual end-to-end task.
- **−3:** The newest version gets 1,006/1,229 fresh simulations right—about 82%, not dependable coverage across unfamiliar cases. **VERSION BLOCK, RESULTS.** Win back with better results on a larger, independently made challenge set.

### 2. Strength of the evidence and the tests — **12/20**
- **−4:** The newest results are team-reported and unconfirmed; fresh simulations do not establish performance in real use. **VERSION BLOCK, RESULTS.** Win back with an outside team reproducing the benchmark and checking the answers.
- **−2:** “817 pass” gives no test coverage, failure breakdown or independent test report. **VERSION BLOCK, RESULTS.** Win back with published test cases, coverage and reproducible logs.
- **−2:** The weak-case counts are small, and newest results give no uncertainty ranges by case family. **VERSION BLOCK, RESULTS.** Win back with larger family-based tests and confidence intervals.

### 3. Honesty about uncertainty and limits — **18/20**
- **−2:** The README’s prominent results (93.2% right) are for the public version, not this newest version; the contrast is easy to miss. **README.md, Results; VERSION BLOCK, RESULTS.** Win back with a clearly labeled newest-version results table and limits beside it.

### 4. Handling poor, missing or misleading data and several causes at once — **9/20**
- **−4:** Missing-data cases are right only 80/173 times. **VERSION BLOCK, RESULTS.** Win back with better missingness detection on varied, independently made cases.
- **−3:** Several-fault cases are right 45/54 times; two faults are often not both identified. **VERSION BLOCK, RESULTS; secant_court/parts.py, parts_disagree.** Win back with both causes correctly found across more layouts and interactions.
- **−2:** Known faults still close a day as fine at HIGH confidence when lost data leaves a few rows or was absent on an earlier day. **VERSION BLOCK, KNOWN OPEN FAULTS; secant_court/observe.py, false_alarm.** Win back by refusing HIGH closure in those cases.
- **−2:** A column containing “job” or “batch” can trigger the wrong table interpretation. **VERSION BLOCK, KNOWN OPEN FAULTS.** Win back with format and schema tests that block this false match.

### 5. Value and clarity for hackathon judges — **15/20**
- **−2:** The README promises broad capabilities (“reads any format,” “every claim” backed by evidence) that these supplied files cannot verify. **README.md, Built in / Architecture.** Win back with judge-ready demonstrations and checks for those claims.
- **−2:** The newest version is not merged, and the complete changed code and result files are not supplied here. **VERSION BLOCK; supplied `secant_court/court.py`.** Win back with a runnable, version-matched release and benchmark artifacts.
- **−1:** Benchmark timing for the documented version is explicitly “Not measured.” **docs/benchmarks.md, Speed.** Win back with repeatable timing on the newest version.

**TOTAL: 62/100** — checked twice: 8+12+18+9+15 = 62; deductions are 12+8+2+11+5 = 38, and 100−38 = 62.

**BIGGEST WEAKNESS:** Strong-looking results mostly come from the team’s own simulations, while performance on recorded real outages is poor.

**THREE FIXES:**
1. Test on a substantial set of new, independently recorded data incidents: **+6**.
2. Fix missing-data and multi-cause failures, especially false “healthy” closures: **+5**.
3. Publish the complete newest version and reproducible, independently checked benchmark artifacts: **+3**.

**NOT CHECKED:** I could not run the project, inspect the full newest code or verify its reported results, test a live platform, or confirm the claimed safety controls in operation.
