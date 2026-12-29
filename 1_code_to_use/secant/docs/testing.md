# Testing

Two questions, two tools:
- **Does the code do what it says?** The test suite, below.
- **Are the answers right?** The benchmark, in [benchmarks.md](benchmarks.md).

## Run it

```bash
python -m pip install -r requirements-dev.txt   # once; the setup installs only what Secant runs on
python -m pytest -q                 # everything
python -m pytest -q -k service      # one part
ruff check .                        # style and unused code
sh scripts/run_all.sh               # tests, sample incidents, usage declaration, small benchmark
```

Tests of the console's own code need Node 22.18 or newer and are skipped without it. The console has two sets of its own, run in `frontend/` after `npm ci`:

```bash
npm test                            # the functions that decide what a page says
npm run e2e                         # a browser walks through every page against a real service on a fresh sample company
```

### Screenshots of all five dashboards

One command starts the demonstration on a folder of its own, breaks one night and one made-up server, waits until both are noticed, and takes a picture of every part of every dashboard. About five minutes. The data is made up and says so; the investigations are real.

On Windows, in PowerShell, from Secant's folder. It uses the Edge that is already there:

```powershell
cd frontend
npm ci
npm run pictures
start ..\outputs\pictures
```

With Chrome instead: `$env:BROWSER = "chrome"` before `npm run pictures`. On macOS or Linux: `BROWSER=chrome npm run pictures`. The Python is the one in `.venv`; `PYTHON` names another.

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
| The page shows real results | `test_web.py`: every request of the console is one the API answers, and no text is ever put in as markup. `test_service.py` reads the same answers. `frontend/e2e/walk.ts` breaks the sample company, follows the run, approves, repairs, checks again, and opens every page of every incident at four screen sizes |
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
| Every page with real answers | `test_pages.py`: a service runs, one incident is investigated, and each page of the console is drawn with its answers in Node. A page that breaks is found; one that only looks wrong needs a browser |
| Load and recovery | `test_load.py`: many at once, a service that is killed, odd requests to every route; `bench/load.py` with more servers, results in [live_signals.md](live_signals.md#how-many-servers-one-service-carries) |
| End to end | `test_service.py`: from a broken night to a checked fix |
| Speed | `bench/scale.py`; results in [benchmarks.md](benchmarks.md#large-platforms) |

## Do the tests notice?

A safety test that can't fail proves nothing. Each safety rule was switched off by hand once, and the tests had to turn red. All did, after one had to be rewritten: the test for leaked secrets had searched for a secret that was never in the data.

## A fresh copy

What someone gets who clones the repository, tried on Windows 11:
- The project was committed to an empty Git repository and cloned. All files were in the clone, byte for byte.
- `setup.ps1` (PowerShell) and `setup.sh` (Git Bash) each ran in such a clone. Both ended with a finished investigation and a console that answered.
- `setup.ps1` also ran in a clone from GitHub with nothing installed, on 24 December 2026. The first try failed: PyPI didn't answer in time. The script now waits longer, tries again, and installs only what Secant runs on. With that change it took 51 seconds. pip may have reused packages from the failed try.
- The demo then ran from that installation. Secant opened the incident about five seconds after the broken night.

On every push GitHub installs the packages on Linux, runs all tests and a small benchmark, builds the image, and starts it read-only as an ordinary user. Not tried: macOS, and a whole investigation inside the container.

## The last full run

<!-- results -->
29 December 2026, 00:53 (India), Linux, Python 3.13: **951 passed, 0 failed**. Counted from the log of the run ([tests.json](results/tests.json)).
<!-- end -->
