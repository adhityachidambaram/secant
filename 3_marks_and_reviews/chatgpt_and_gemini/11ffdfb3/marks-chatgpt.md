# ChatGPT's marks for round 9 (commit 11ffdfb3)

Asked through Priya's Make account, scenario 9447079. Question: ../marks/question-11ffdfb3.txt, word for word. Files sent by Make: README.md, docs/benchmarks.md, secant_court/court.py at public commit ea9d6e3. ChatGPT ran nothing and was not told any earlier mark or Gemini's answer. Answers are word for word.

## Run 1: 56 of 100
Asked 29 Dec 2026, 00:33 IST. Run id 6bdd6b3362ca4fab83284790fad82788, model gpt-6-luna, 24813 tokens in, 2294 out.

## 1. Finding the true cause in real, unfamiliar outages — **8/20**
- **−3:** Real-system results are weak: PetShop 20/68, TeaStore 11/41 and Social Network 1/9, measured on round 6. **Where:** VERSION BLOCK, “Outages of real systems recorded by other people.” **Win back:** rerun the newest version on these cases and show independently checked results.
- **−3:** The TeaStore rule was made from seven outages the team had already examined; that is not an unfamiliar-outage test. **Where:** VERSION BLOCK, same section. **Win back:** test on TeaStore cases withheld from rule development.
- **−3:** RCAEval’s high scores are for locating faulty services from telemetry, not for replaying data-platform incidents; the rule was developed on the 375 failures. **Where:** `docs/benchmarks.md`, “Data we didn’t make.” **Win back:** blind tests of the full diagnosis method on outside data-platform incidents.
- **−3:** The 1,229-case accuracy results are round 7, not this version; round 8’s matching answers are not a reported newest-version accuracy score. **Where:** VERSION BLOCK, “RESULTS.” **Win back:** publish scored newest-version results by case and failure family.

## 2. Strength of the evidence and the tests — **9/20**
- **−3:** The 987 passing unit tests do not establish that diagnoses are right in real incidents; one test is skipped. **Where:** VERSION BLOCK, “RESULTS.” **Win back:** publish test coverage and independently reviewed diagnosis tests.
- **−3:** The main outage scores are team-made simulations, opened once, with only a claim of no outsider confirmation. **Where:** VERSION BLOCK, “RESULTS”; `docs/benchmarks.md`, “What these numbers don’t say.” **Win back:** an external team runs a preregistered test and checks labels.
- **−3:** The benchmark document reports older engine results, not round 9; its very high RCAEval figure is explicitly on a rule developed using that data. **Where:** `docs/benchmarks.md`, engine marker and “Data we didn’t make.” **Win back:** update the benchmark from the newest commit and separate training from test cases.
- **−2:** The weak missing-data and wrong-alert-time results are reported, but there is no breakdown of what the system missed or why. **Where:** VERSION BLOCK, “RESULTS.” **Win back:** release case-level errors and a failure analysis.

## 3. Honesty about uncertainty and limits — **16/20**
- **−2:** Unsettled confidence is admitted to be uncalibrated on unfamiliar failures, so its numeric confidence is not dependable there. **Where:** VERSION BLOCK, “KNOWN OPEN FAULTS.” **Win back:** calibration tests on held-out unfamiliar failure families.
- **−2:** README claims such as “Reads any format” and “Confidence is earned” sound broader than the documented failures and limits justify. **Where:** `README.md`, “Built in” and “Six decisions that shape it.” **Win back:** qualify those claims and link each to newest-version evidence and known exceptions.

## 4. Handling poor, missing or misleading data and several causes at once — **8/20**
- **−4:** Missing-data cases are right only 80/173; this is a major weakness for incomplete incident evidence. **Where:** VERSION BLOCK, “RESULTS.” **Win back:** improve and retest this group on fresh, independently checked cases.
- **−3:** Two faults can still cancel out and be called fine at HIGH when no rows are lost (8/8 in the small test). **Where:** VERSION BLOCK, “KNOWN OPEN FAULTS.” **Win back:** block that false closure and test across varied tables and histories.
- **−3:** Four or more faults yield only one named cause, and faults harmful only together can both be cleared. **Where:** VERSION BLOCK, “KNOWN OPEN FAULTS.” **Win back:** handle these cases and demonstrate reliable multi-cause results.
- **−2:** Known input-shape faults can overwrite or misread distinct series/regions, and treat an `ERROR` span as success. **Where:** VERSION BLOCK, “KNOWN OPEN FAULTS.” **Win back:** preserve labels and regions and test status parsing against varied real exports.

## 5. Value and clarity for hackathon judges — **15/20**
- **−2:** The newest version is not merged, and the supplied public code does not include its key changed functions. **Where:** VERSION BLOCK introduction and function excerpts; public `secant_court/court.py`. **Win back:** provide a runnable, reviewable commit with the full diff.
- **−2:** The polished README’s headline results do not describe the newest version and can overstate what the new evidence establishes. **Where:** `README.md`, “Results”; `docs/benchmarks.md`. **Win back:** replace headline figures with version-labelled, current results.
- **−1:** No newest-version timing result is supplied. **Where:** `docs/benchmarks.md`, “Speed”; VERSION BLOCK, “RESULTS.” **Win back:** publish reproducible timing on stated hardware.

**TOTAL: 56/100** (8 + 9 + 16 + 8 + 15 = 56; deductions total 44, so 100 − 44 = 56.)

**BIGGEST WEAKNESS:** The system still makes serious mistakes on incomplete evidence and interacting causes, while its strongest broad claims rely mainly on team-made tests.

**THREE FIXES:**
1. Resolve false “fine” verdicts on cancellation and missing data; test broadly: **+6**.
2. Run the newest version on blind, independently labelled real data-platform incidents: **+5**.
3. Improve multi-cause diagnosis beyond three faults and test interacting faults: **+4**.

**NOT CHECKED:** I could not run the project, inspect the unmerged commit beyond the supplied excerpts, verify the team’s results, or assess its live security and read-only behaviour.

## Run 2: 61 of 100
Asked 29 Dec 2026, 00:36 IST. Run id 409a1ee2c7264f3fb326966c602fff5a, model gpt-6-luna, 24813 tokens in, 2497 out.

### 1. Finding the true cause in real, unfamiliar outages — **10/20**
- **−4:** The real-system results are weak: PetShop, TeaStore and Social Network total 32/118, measured on an older version; the new TeaStore rule was built from seven outages already examined. **Place:** VERSION BLOCK, “Outages of real systems.” **Win back:** test the newest frozen version on a larger set of genuinely unseen outages.
- **−3:** The newest version was not scored on the 1,229 simulated outages; round 7 scored 1,006 right, and round 8’s matching answers are not a round 9 evaluation. **Place:** VERSION BLOCK, “RESULTS.” **Win back:** publish round 9’s scored results on a frozen, unseen set.
- **−3:** RCAEval tests service ranking from telemetry, not Secant’s claimed data-platform replay and root-cause method. **Place:** `docs/benchmarks.md`, “Data we didn’t make.” **Win back:** evaluate end-to-end replay on outside data-platform incidents with known causes.

### 2. Strength of the evidence and the tests — **11/20**
- **−3:** The main outage tests and the added warehouse incidents are team-made; no outsider confirmed the results. **Place:** VERSION BLOCK, “RESULTS”; `docs/benchmarks.md`, “What these numbers don’t say.” **Win back:** independent, blind evaluation with published cases and scoring.
- **−3:** The headline benchmark figures describe an older engine, not this newest version. The version block says round 7 was measured on round 7, while round 8 only matched its answers. **Place:** `README.md`, “Results”; `docs/benchmarks.md`, engine line and benchmark tables; VERSION BLOCK. **Win back:** replace them with a complete round 9 benchmark and per-case outcomes.
- **−2:** The weak categories are substantial: only 80/173 with missing data, 53/93 with mistimed alerts, and 18/27 dependency outages. **Place:** VERSION BLOCK, “RESULTS.” **Win back:** improve these categories and repeat the tests on new cases.
- **−1:** The 987 passing unit tests do not establish real-world accuracy. **Place:** VERSION BLOCK, “Unit tests.” **Win back:** report blind end-to-end tests, including wrong confident answers.

### 3. Honesty about uncertainty and limits — **16/20**
- **−2:** README’s broad claims sit beside older benchmark results; they can be mistaken for results from the newest build. **Place:** `README.md`, “What it does” and “Results”; `docs/benchmarks.md`, engine line. **Win back:** clearly mark every claim and metric by version, and update them after round 9.
- **−2:** The newest version admits that confidence for unsettled answers is not calibrated on unfamiliar failures. **Place:** VERSION BLOCK, “KNOWN OPEN FAULTS.” **Win back:** publish calibration results on unfamiliar, independently sourced failure types.

### 4. Handling poor, missing or misleading data and several causes at once — **9/20**
- **−3:** Missing data still yields poor results, and one missed outage type is cause outside the bundle. **Place:** VERSION BLOCK, “RESULTS.” **Win back:** improve missing-evidence detection and show when the cause may be absent from the supplied data.
- **−3:** Two offsetting faults can still be declared fine at HIGH confidence; faulty ledger and metric shapes can also be misread. **Place:** VERSION BLOCK, “KNOWN OPEN FAULTS.” **Win back:** detect these cases and fail open to uncertainty in adversarial tests.
- **−3:** Four or more faults are reduced to one named cause; faults that only harm together may both be cleared; competing ledger explanations can be settled prematurely. **Place:** VERSION BLOCK, “KNOWN OPEN FAULTS.” **Win back:** test and correctly preserve multi-cause and unresolved outcomes.
- **−2:** Secret masking still misses passwords after `--password`, session cookies and some tokens. **Place:** VERSION BLOCK, “KNOWN OPEN FAULTS.” **Win back:** add tested patterns and leak checks for those forms.

### 5. Value and clarity for hackathon judges — **15/20**
- **−2:** The README presents impressive but older-version results without a clear warning beside the claims. **Place:** `README.md`, “Results”; `docs/benchmarks.md`, engine line. **Win back:** publish a concise, version-matched scorecard.
- **−1:** The warehouse evidence is promising but small: 66 made-up incidents, with one confident wrong answer. **Place:** VERSION BLOCK, “Data warehouse days, fresh.” **Win back:** expand the blind warehouse set.
- **−1:** Newest-version timing is not measured, despite performance claims and scale tables for an earlier build. **Place:** `docs/benchmarks.md`, “Speed” and “Large platforms.” **Win back:** rerun both on round 9.
- **−1:** Judges cannot verify the unmerged version from the supplied code, which is only three functions. **Place:** VERSION BLOCK, “THREE FUNCTIONS OF THE NEWEST VERSION.” **Win back:** provide the full commit and reproducible run instructions.

**TOTAL: 61/100.** Check 1: marks sum to 10+11+16+9+15=61. Check 2: deductions sum to 10+9+4+11+5=39; 100−39=61.

**BIGGEST WEAKNESS:** The newest build’s strongest accuracy claims are not backed by a blind, end-to-end test of that build on real unfamiliar data-platform outages.

**THREE FIXES:**
1. Blind round 9 evaluation on outside data-platform incidents: **+8**.
2. Fix missing-data, offsetting-fault and multi-cause failures, then test them blindly: **+7**.
3. Publish current-version, independently reproducible benchmarks and calibration: **+4**.

**NOT CHECKED:** The unmerged commit beyond the three shown functions, its test suite and benchmark runs, and performance or safety in a real deployment.
