# Testing

Two questions, two tools:
- **Does the code do what it says?** The test suite, below.
- **Are the answers right?** The benchmark, in [benchmarks.md](benchmarks.md).

## Run it

```bash
python -m pytest -q                 # everything
python -m pytest -q -k service      # one part
ruff check .                        # style and unused code
sh scripts/run_all.sh               # tests, sample incidents, usage declaration, small benchmark
```

Tests of the console's own code need Node and are skipped without it.

## What the brief asked to verify

| Asked | Test |
|---|---|
| Ingestion works | `test_ingest.py`: a real Git repository, warehouse, runs, logs and ledger are made and read. `test_any_bundle.py`: the same incident in five formats gives the same answer; Google Cloud exports; notes and a log alone |
| Telemetry is processed correctly | `test_telemetry.py` |
| Anomalies are found | `test_ingest.py` (quiet and broken days), `bench/detection.py` (rates) |
| Dependencies are reconstructed | `test_ingest.py`: from the queries themselves, dbt references included |
| Hypotheses are produced | `test_secant_court.py`, `test_repair_engine.py` |
| Conclusions have evidence | `test_citations.py`, `test_agent_safety.py` |
| Agents keep to their permissions | `test_readonly.py`, `test_agent_safety.py` |
| Approval is enforced | `test_service.py`: roles, one-time ticket, evidence opened first, exact plan |
| Errors are survived | `test_agent_safety.py` (a Court that breaks, damaged files), `test_service.py` (a run that breaks), `test_commands.py` (wrong files and settings) |
| The page shows real results | `test_web.py`: every request of the console is one the API answers, and no text is ever put in as markup. `test_service.py` reads the same answers. The console itself was walked through by hand |
| It recovers from failed parts | `test_service.py`: a restart closes what was cut off and takes up what waited |

## By kind

| Kind | Where |
|---|---|
| Unit | `test_repair_engine.py`, `test_playbooks.py`, `test_redaction.py`, `test_schemas.py`, `test_bench.py` |
| Integration | `test_ingest.py`, `test_any_bundle.py`, `test_full_evidence.py`, `test_merge.py` |
| API and database | `test_service.py` |
| Command line | `test_commands.py`, `test_approval_page.py` |
| Agent workflow | `test_agent_safety.py`, `test_observe_generic.py`, `test_harness.py` |
| Learned part | `test_bench.py`; held-out families in `bench/train_belief.py` |
| Security | `test_readonly.py`, `test_injection.py`, `test_service.py`; group `hostile` in the benchmark |
| Broken parts on purpose | `test_agent_safety.py`, `test_evidence_removal.py`, `test_no_ledger.py` |
| End to end | `test_service.py`: from a broken night to a checked fix |
| Speed | `bench/scale.py`; results in [benchmarks.md](benchmarks.md#large-platforms) |

## Do the tests notice?

A safety test that can't fail proves nothing. Each safety rule was switched off by hand once, and the tests had to turn red. All did, after one had to be rewritten: the test for leaked secrets had searched for a secret that was never in the data.

## A fresh copy

What someone gets who clones the repository, tried on Windows 11:
- The project was committed to an empty Git repository and cloned. All files were in the clone, byte for byte.
- `setup.ps1` (PowerShell) and `setup.sh` (Git Bash) each ran in such a clone. Both ended with a finished investigation and a console that answered.
- The packages were already in place, so the download from PyPI was not part of this trial.

Not tried: macOS, Linux, the Docker image, and the workflow in `.github/`.

## The last full run

<!-- results -->
24 December 2026, 21:06, Windows 11, Python 3.13: **585 passed, 0 failed**. Counted from the log of the run ([tests.json](results/tests.json)).
<!-- end -->
