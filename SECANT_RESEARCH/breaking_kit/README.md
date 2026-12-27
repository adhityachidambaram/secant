# Secant breaking kit

A set of incident bundles built to make Secant fail, each with its right answer written down before Secant ran on it.

## Run it
```
python SECANT_RESEARCH/breaking_kit/run_kit.py
```
- Runs Secant on every folder in `cases/` and prints pass or fail for each case, grouped by gap. Full results go to `results.json`.
- `--code <folder>` runs another Secant checkout on the same cases.
- A kit that passes everything is too easy. Failures are the point.

## What a case is
- `cases/<case>/`: the bundle as a person would hand it over: `otlp_export.json` (traces), `metrics.prom`, `logs.jsonl`, `alertmanager.json` (any of them may be missing on purpose).
- `cases/<case>/expected.json`: the gap it tests, whether it is rebuilt from a public write-up or invented, the story, the right answer and why, and the fairness check.

## How a case passes
- Most cases expect a service to be named. Naming one of `services` passes.
- Some cases expect Secant to say it can't tell. Naming nothing passes, and so does naming one of `also_ok_services` without certainty.
- Every failure is one of:
  - **sure and wrong**: a cause named with high confidence that is not right (the worst kind)
  - **unsure and wrong**: a wrong cause, not claimed as certain
  - **missed**: nothing named where the evidence shows a cause
  - **crashed**: Secant stopped with an error

## Where the cases come from
- `live_*`: live scenarios recorded on the testbed (`record.py`), 3 different systems each.
  - Rebuilt from public write-ups: `gh_*` from GitHub's availability report for November 2026, `az_*` from Azure Storage's review YG6T-SK8 (13 to 14 December 2026). Only the shape is rebuilt (what failed first, what made it worse, what lasted); the services and numbers are the testbed's.
  - Invented: every other `live_*` scenario.
- `damaged_*`: invented. A plain fault recorded for this kit (`base.py`, seeds 31001 on), then damaged in one way real data is damaged (`make_cases.py`).

## Fair cases only
- `check_fair.py` ran before Secant: a simple check, separate from Secant, that the expected service shows clearly in the bundle (failures start there, its spans slow down, a metric moves far, or new error lines). Where nothing shows it, the expected answer was changed to "can't tell" and the reason written into `expected.json`.

## Rebuild from scratch
```
python SECANT_RESEARCH/breaking_kit/record.py      # live scenarios, about 15 minutes
python SECANT_RESEARCH/breaking_kit/base.py        # plain faults to damage
python SECANT_RESEARCH/breaking_kit/make_cases.py
python SECANT_RESEARCH/breaking_kit/check_fair.py
```
Recordings depend on timing, so a rebuild gives new cases, not the same ones.

## Rule
- These cases are now opened. A change to Secant made after reading them must be judged on fresh cases, not on these.
