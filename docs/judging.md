# Secant Level 2 judging walkthrough

Start at the [review index](../level2/index.html). Use the [setup instructions](../README.md#quick-start) with Python 3.13. Run `python -m bench.submission` from the project root. The preflight checks the local review links, required assets, design page limit and saved report consistency. It cannot establish live performance or originality.

## A five-minute demonstration

1. Open the [SQL alert](../level2/inputs/03_sql_change/alert.json). The observed and expected amounts differ by 28,539.19. Open a terminal at the project root and run the commands below.
2. Inspect the investigation timeline. Open a citation, compare competing hypotheses and explain why the missing rows propagate to the billing report. Check which suspect changed the result on the isolated copy.
3. Inspect the proposed join change and its inverse. Explain risk, verification and rollback. In a local sample run, request investigation and show the decision record. A fresh review is required for a different decision. Approval never applies a patch.
4. Open the [unconfirmed deployment](../level2/reports/09_code_defect/approval_package.html) and explain why the engine requests a controlled comparison. Compare the [false alarm](../level2/reports/10_false_alarm/approval_package.html) and the [weak signal](../level2/reports/11_weak/approval_package.html).
5. Show the [inconclusive unit correction](../level2/paired/wrong_unit+legit_edit/verification.json). A matching total cannot establish that intermediate tables recovered.

```sh
python -m agent --level 2 --bundle level2/inputs/03_sql_change --out runs/judge-sql
python -m agent.review --package runs/judge-sql/approval_package.json
```

## Where to inspect each FAQ criterion

| Q74 criteria | Evidence |
|---|---|
| 1–2. Problem and architecture | [Slides](secant_slides.pdf) and [design](design_document.pdf) |
| 3–5. Detection, autonomy and diagnosis | [Trace](../level2/reports/03_sql_change/reasoning_trace.json), competing hypotheses and false alarm above |
| 6–8. Grounding, correlation and impact | [Evidence](../level2/reports/03_sql_change/evidence_store.json), causal chain, severity and affected components in the [package](../level2/reports/03_sql_change/approval_package.json) |
| 9–11. Generalisation, robustness and uncertainty | [External case limitations](round10c/README.md), [regression tests](../tests/test_round10c_followup.py) and weak signal |
| 12–13. Innovation and responsible AI | [Counterfactual tests](../secant_court/trial.py), [redaction](../guardrails/redactor.py) and [decision gate](../agent/gate.py) |
| 14–17. Efficiency, practical use, reproducibility and demo | [Measured usage](usage_declaration.md), [live signals](live_signals.md), [reproduction](../level2/README.md) and [existing video](secant_demo.mp4) |
| Level 2. Correctness, feasibility and minimality | [SQL recommendation](../level2/reports/03_sql_change/approval_package.html#fix), paired exports and [results](../level2/results.json) |
| Level 2. Risks, validation, rollback, package and approval | Review the proposed diff, inverse, checks, [schema](../level2/approval.schema.json) and [review tests](../tests/test_level2_review.py) |

## Independent evaluation

Keep the expected answer outside the incident folder. Vary identifiers and evidence independently. Test conflicting signals and legitimate edits alongside a fault. Record first candidate, confirmed cause, unsupported assertions, abstentions, replay outcome and any blocked approvals separately. A generated scenario from a familiar generator is weaker evidence than a new independent failure.

## Follow-up evaluation

The archived 34-case external development set produced 33 readable cases and one refusal after the mixed telemetry and report changes. The previous revision read 31. The two additional cases remained inconclusive. The grader still credited six correct answers and recorded three incorrect causes and one healthy case blamed. No held-out accuracy is claimed.

The independent reference option is tested on controlled fixtures. No independently validated reference was supplied for the inconclusive unit conversion. Its recovery remains unverified. See the [recovery instructions](../level2/README.md#checking-an-independent-recovery-export).
