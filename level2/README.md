# Secant | Level 2 submission guide

Open [the review index](index.html) after extracting the archive. The collected cases run locally without a cloud account. Every proposed repair stops at human review. No decision authorizes Secant to execute a change.

## Submission files

| FAQ Q68 | Where to look |
|---|---|
| Presentation | [Slides](../docs/secant_slides.pdf) and [editable deck](../docs/secant_slides.pptx) |
| Source | The entire extracted repository, including the engine, playbooks, CLI and review service |
| Setup | [Root README](../README.md) and the commands below |
| Demonstration | [Original platform recording](../docs/secant_demo.mp4) |
| Sample incidents | [20 input folders](inputs/) and [paired exports](paired/) |
| Outputs | [Review index](index.html), [benchmark records](results.json), [JSON schema](approval.schema.json) |
| Technical design | [Three-page design document](../docs/design_document.pdf) |
| Usage declaration | [Model, service and resource disclosures](../docs/usage_declaration.md) and each report's usage.json |

## Reproduce a live investigation

Run these commands from the extracted repository root with Python 3.13. Activate the virtual environment using the command for your operating system. Keep SECANT_API_KEY unset for the offline demo. The repository default remains Level 1.

```sh
python -m venv .venv
# Linux or macOS
. .venv/bin/activate
# Windows PowerShell uses .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m agent --level 2 --bundle level2/inputs/03_sql_change --out runs/review
python -m agent.review --package runs/review/approval_package.json
```

Visit http://127.0.0.1:8765/ on the same machine. The local demonstration records a named decision in the output directory. Use the [authenticated service](../docs/runbook.md) for roles and evidence-opening requirements. The offline HTML file can generate a review command. It cannot save a decision by itself.

1. Read the initial alert in [alert.json](inputs/03_sql_change/alert.json). The report is 28,539.19 below the ledger. This figure uses the report's units and does not establish a financial loss.
2. Open the timeline and compare all four suspects. The verified replay and change records are E5 and E1. The candidate SQL brings back unmatched rows and restores the total to 372,344.23 on the copy.
3. Inspect the proposed diff, inverse diff, affected components, SLA and validation checks. Confirm the five historical totals before publishing. Diffs are review artifacts. Verify the deployed version and snapshot the affected partitions before any manual intervention.
4. Use **Send back** to request another export. In the service, submit the updated evidence as another version. An earlier plan hash cannot authorize a revised plan.
5. Show [weak evidence](reports/11_weak/approval_package.html#decision), [an estimated repair](reports/01_pipeline_failure/approval_package.html#fix) and [a false alarm](reports/10_false_alarm/approval_package.html). The first two withhold approval. A false alarm can be acknowledged without proposing a change.

## Inspect the scores and rerun the checks

```sh
python -m bench.level2_verify
python -m harness.replay --trace level2/reports/03_sql_change/reasoning_trace.json
python -m bench.level2 --out runs/level2-reproduction --seed 20270423
python -m bench.level2_verify --root runs/level2-reproduction --paired runs/paired-reproduction
python -m pip install -r requirements-dev.txt
python -m pytest -q tests/test_level2_review.py tests/test_level2_remediation.py
```

Use fresh output paths for repeat runs. Generation writes answer keys beside the incident folders. The investigation subprocess receives only the individual evidence directory. Change the seed to vary names, data and distractors. These synthetic cases use known generators. The panel's unseen incidents remain an independent test.

| Measure | Result | Definition |
|---|---:|---|
| First candidate | 18/18 | Top identifier matches the injected fault, including provisional leads |
| Target and action | 16/18 | First step targets the fault and names the expected category |
| Scope | 16/18 | Steps name only the planted cause. This checks scope, not optimality |
| Plan fields | 16/18 | Includes risk, validation, reversals, justification and an inverse for each supplied diff |
| Replay | 5/9 | The copy passed its check. Four estimates blocked approval. Seven plans lacked a measured replay |
| Controls | 2/2 | False alarm recognized and weak evidence withheld |
| Read-only boundary | 20/20 | Input file digests unchanged and human gate pending |

Both application-code cases ranked the correct change first but lacked direct evidence tying the release to the damaged rows. They retain the symptom class and request a controlled comparison. No credit is counted for a proposed repair in either case. A match on action type cannot establish whether a human deployment would succeed.

## Independent before-and-after checks

The paired generator creates a second export separately after the agent has committed its checks to the report. Secant never executes a proposed change. All three original exports failed verification. [SQL](paired/bad_edit+legit_edit/verification.json) and [timeout](paired/timeout+legit_edit/verification.json) passed after correction. The [unit conversion](paired/wrong_unit+legit_edit/verification.json) total recovered, yet two averages remained inconclusive. The reviewer should request more historical measurements.

```sh
python -m secant_court.verify --package level2/paired/bad_edit+legit_edit/report/approval_package.json --after level2/paired/bad_edit+legit_edit/after
```

A failed or inconclusive verification exits nonzero. Each report folder contains approval_package.json, approval_package.html, reasoning_trace.json, evidence_store.json and usage.json. The JSON schema documents the package. The impact field reports the signed discrepancy only with an independent ledger. Processor time and peak process memory appear separately from elapsed investigation time.

## Checking an independent recovery export

Use the CLI after an operator has made a separately authorised change. Supply the original reviewed package and a fresh read-only evidence folder. For a planned table check, an operator can supply an independently validated export of the expected state from the same business day.

```sh
python -m secant_court.verify --package runs/review/approval_package.json --after exports/after --reference exports/independent
```

The optional reference must come from a trusted independent process. A copy of the after export is invalid evidence. The verifier rejects the same file but cannot establish provenance for a separate copy. Record the source, business day and reviewer outside the investigated system. Use the same column order and types for both exports.

For planned table checks the verifier compares every row, retaining duplicates and nulls. Input order does not matter. Missing snapshots, mismatched business days, incompatible columns or empty day partitions leave the check inconclusive. A known failed check still blocks recovery. A reference cannot override failed totals, SQL checks, run failures or historical drift. Without a reference the original statistical checks still apply. This command does not execute remediation, lift an approval block or modify the evidence.

## Previously unfamiliar evidence

Timestamped telemetry can mix service readings with numeric thresholds, ratios and rate limits. A report containing a single ISO calendar date and UTC event times may identify changes or ticket references. Ticket identifiers are observations only. Undated or conflicting accounts need a timestamped export before they can be placed on the timeline.
