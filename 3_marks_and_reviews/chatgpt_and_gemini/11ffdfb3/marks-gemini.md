# Gemini's marks for round 9 (commit 11ffdfb3)

Asked through Priya's Make account, scenario 9447080. Same question and files as ChatGPT (../marks/question-11ffdfb3.txt). Gemini ran nothing and was not told any earlier mark or ChatGPT's answer. Answers are word for word.

## Run 1: 81 of 100
Asked 29 Dec 2026, 00:34 IST. Run id 5b03211e16144359ab3530bddeef9754, model gemini-3.5-flash-lite, 28095 tokens in, 973 out.

### 1. Finding the true cause in real, unfamiliar outages
* **Mark:** 14 / 20
* **Deductions:**
  * -3 pts; The system falls back on guessing via time proximity (`RIVAL_UPGRADE`, `LONE_UPGRADE` in `secant_court/where.py`) when direct causation cannot be derived from error lines, risking false attributions on unfamiliar architectures; file: `secant_court/where.py`, function `_which_change`; Win back with: Require a successful replay verification or strict dependency link before naming a change, rather than falling back to temporal proximity.
  * -3 pts; Real-world system performance on unfamiliar out-of-distribution outages (e.g., Social Network 1/9) remains extremely weak and unmeasured in newer versions; file: `docs/benchmarks.md`, section *Outages of real systems recorded by other people*; Win back with: Publish updated evaluation results on the full Social Network and TeaStore benchmark sets with the newest commit.

### 2. Strength of the evidence and the tests
* **Mark:** 16 / 20
* **Deductions:**
  * -2 pts; Two faults that hide each other are still incorrectly closed as fine at `HIGH` confidence when table row counts remain intact; file: `secant_court/court.py` (Known Open Faults); Win back with: Extend differential replay combinations to detect multi-fault inversions where net effects cancel out.
  * -2 pts; Span status containing the literal string `"ERROR"` is counted as a success in ledger evaluation, undermining trace credibility; file: `secant_court/court.py` (Known Open Faults); Win back with: Fix span status parsing to correctly recognize `"ERROR"` as a failure state.

### 3. Honesty about uncertainty and limits
* **Mark:** 17 / 20
* **Deductions:**
  * -2 pts; Stated confidence intervals for unsettled answers are explicitly uncalibrated on unfamiliar failure modes; file: `docs/benchmarks.md`, section *Known Open Faults*; Win back with: Implement empirical calibration scaling for out-of-distribution failure types.
  * -1 pt; When two explanations close the gap to the ledger, the system arbitrarily settles on `MEDIUM` confidence instead of leaving it open; file: `secant_court/court.py` (Known Open Faults); Win back with: Surface both explanations as co-equal leads when the residual gap is identical.

### 4. Handling poor, missing or misleading data and several causes at once
* **Mark:** 15 / 20
* **Deductions:**
  * -3 pts; Missing data test cases score lowest among simulated outages (80 of 173 right), showing vulnerability when critical inputs are absent; file: `docs/benchmarks.md` / VERSION BLOCK; Win back with: Improve imputation heuristics and uncertainty propagation when key tables or columns are missing.
  * -2 pts; Four or more separate faults are largely unhandled (only one is named, 1 of 4 cases); file: `secant_court/court.py` (Known Open Faults); Win back with: Expand combinatorial undo search spaces beyond the current limit of three edits.

### 5. Value and clarity for hackathon judges
* **Mark:** 19 / 20
* **Deductions:**
  * -1 pt; Setup instructions rely on multi-platform PowerShell and shell scripts without fallback guidance for standard manual virtual environment configuration; file: `README.md`, section *Quick start*; Win back with: Include explicit manual fallback instructions for environment creation.

---

### TOTAL: 81 / 100
### BIGGEST WEAKNESS: Performance on multi-fault cascades (4+ faults) and real unfamiliar systems (Social Network) lags behind simulated single-fault benchmarks.
### THREE FIXES:
1. **Expand multi-fault replay combinations:** Increase the combinatorial undo limit beyond three edits to reliably capture systems with 4+ simultaneous faults (+4 marks).
2. **Refine trace status parsing:** Correct the span parser so that `"ERROR"` is evaluated as a failure instead of a success (+3 marks).
3. **Calibrate out-of-distribution confidence:** Apply dynamic penalty factors to stated confidence when encountering unseen failure classes (+3 marks).
### NOT CHECKED: Real-world deployment stability on active, live production data warehouses outside of isolated static bundles and simulated benchmarks.

## Run 2: 70 of 100
Asked 29 Dec 2026, 00:36 IST. Run id 1ba0b6e82d4a4769bff9c4c0d26f8994, model gemini-3.5-flash-lite, 28095 tokens in, 906 out.

1. Finding the true cause in real, unfamiliar outages
Mark: 12/20
- Deduction: 4 points; 375 RCAEval cases were tested only on telemetry with a rule developed on them, making them non-blind training data; docs/benchmarks.md; publish a clean train/test split on unseen external data.
- Deduction: 2 points; The system has zero real-world incident replays outside of self-made test fixtures and synthetic suites; docs/benchmarks.md; run Secant on public real-world post-mortems with actual SQL/warehouse states.
- Deduction: 2 points; Only 1 out of 9 public Social Network outages from RCAEval was successfully diagnosed; docs/benchmarks.md; rewrite telemetry correlation weights specifically for graph-like microservice dependency topologies.

2. Strength of the evidence and the tests
Mark: 14/20
- Deduction: 3 points; Two faults that hide each other are still incorrectly closed as fine at HIGH confidence when no row is lost; secant_court/court.py (KNOWN OPEN FAULTS); update counterfactual world generation to evaluate independent multi-column directional value shifts.
- Deduction: 2 points; When two explanations close the gap to the ledger, the engine arbitrarily settles on MEDIUM instead of maintaining ambiguity; secant_court/where.py; retain multiple competing candidate changes with fractional belief weights.
- Deduction: 1 point; A span whose status is literally the word "ERROR" incorrectly counts as a success; Known Open Faults; fix parsing logic in span ingestion to handle explicit error statuses properly.

3. Honesty about uncertainty and limits
Mark: 15/20
- Deduction: 3 points; Stated confidence for unsettled answers is explicitly uncalibrated on unfamiliar failure kinds; Known Open Faults; map out-of-distribution failure signatures to automatic epistemic uncertainty penalties.
- Deduction: 2 points; The engine forces a single resolution or drops to low without explicitly computing the information gain of unknown branches; secant_court/where.py; surface the entropy of counterfactual worlds directly in the UI.

4. Handling poor, missing or misleading data and several causes at once
Mark: 13/20
- Deduction: 3 points; Four or more separate independent faults result in only one being named, and interacting joint-harm faults are completely cleared; Known Open Faults; extend the combinatorial search space of $W$ beyond three undos.
- Deduction: 2 points; Ledgers with one row per region are collapsed and read solely as their last region's number, destroying regional context; Known Open Faults; partition ledger evaluation dynamically by spatial/regional dimensional keys.
- Deduction: 2 points; Prometheus metric series that differ solely in a single label overwrite one another in storage; Known Open Faults; incorporate full label sets into the primary timeseries identity hashing key.

5. Value and clarity for hackathon judges
Mark: 16/20
- Deduction: 2 points; README highlights 93.2% accuracy while burying the fact that all evaluation datasets and injectors are self-authored; README.md; include a prominent methodological limitation banner directly inside the main README results section.
- Deduction: 2 points; Code contains multiple deep control-flow overrides and heuristic flags (e.g., `SILENT_RIVAL`, `RIVAL_UPGRADE`) that obscure the core counterfactual logic; secant_court/where.py; refactor ad-hoc boolean control switches into unified scoring weights.

TOTAL: 70/100
BIGGEST WEAKNESS: The core counterfactual replay engine is heavily benchmarked against self-generated synthetic incidents rather than complex, unfamiliar, third-party production outages.
THREE FIXES:
1. Implement multi-label time-series storage and regional ledger partitioning (+4 marks)
2. Expand the counterfactual search space ($W$) to handle four or more simultaneous faults (+3 marks)
3. Publish a fully blind, third-party evaluated test run on an independent open-source data platform dump (+3 marks)
NOT CHECKED: Real-world database performance under high-concurrency production load, and actual UX ergonomics of human approvers during live fire drills.
