# Secant

**A number on your data platform is wrong. Secant finds what broke it, tests that on a copy, and waits for a person.**

Read-only root cause analysis for data platforms. Team **Goofygenhacks**, IITM FedEx SMART Center Hackathon, Shaastra 2027.

![One incident: the cause, and what the report would say without it](docs/assets/incident.png)

## The idea

Every job is green and the revenue is wrong. Ten things changed that day.

- A suspect isn't guilty because it is near the fault, or because it happened just before.
- Secant takes it out again on a **read-only copy**, builds the report anew, and compares the result with an **independent ledger**.
- Guilty is only what the repair can't do without. An honest price rise on the same day moves the number too, and is left alone.
- A language model may name suspects. It can't convict one, and everything works without it.

## Try it

Needs Python 3.13 and Git.

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File setup.ps1
.venv\Scripts\python -m demo.live
```

```bash
# Linux, macOS
./setup.sh
.venv/bin/python -m demo.live
```

The first line makes `.venv` and checks every part once. The second starts the demo. Wherever a document says `python`, it means the one in `.venv`; your usual one doesn't have the packages.

- A small parcel company starts, with twelve quiet nights behind it, and the console opens at `http://localhost:8460`.
- Type `break discount`, then `night`. Secant finds the day by itself.
- Or break it your own way: edit a file in the company's `models/`, commit, type `night`.

One incident without a browser:

```bash
python -m agent --bundle bundles/full_03_sql_error --out outputs/try --level 2
```

### Your incident, in your format

```bash
python -m agent --bundle path/to/your/incident --out outputs/yours     # a file, a folder or a zip
python -m ingest read --bundle path/to/your/incident                   # only shows how it was understood
python -m agent --bundle tests/handwritten/a_note --out outputs/a_note  # try it: a colleague's note, nothing else
```

- **No format to follow.** JSON, JSON Lines, YAML, CSV, plain logs, `git log` with diffs, SQL files, Markdown notes, DuckDB and Parquet files, and zips of these. Records are recognised by what they hold, not by file or field names.
- **Google Cloud's own exports** are read as they are: Cloud Logging and audit logs, BigQuery jobs, Airflow task instances from Composer, Cloud Monitoring incidents, Service Health events.
- **Nothing is guessed silently.** Every package lists what was understood, what was assumed and what was not used. A field that looks like the answer is never read.
- **No ledger, no warehouse, no metrics?** It still runs, says what is missing, and stays at LOW or MEDIUM.

A whole project, watched every night, needs one file, `secant.yaml`, and read access: [docs/setup.md](docs/setup.md#your-own-project).

## How it finds a cause

```mermaid
flowchart LR
  P["Platform<br/>Git, warehouse, runs,<br/>logs, ledger"] -->|read| I["Find the odd day<br/>freeze the evidence"]
  I --> S["Suspects:<br/>every change, failed job,<br/>shared dependency"]
  S --> T["Test each one<br/>time, path, output,<br/>others that share it"]
  T --> R["Undo it on a copy<br/>every combination"]
  R --> V["Which repair restores<br/>the ledger?"]
  V --> G["Approval package<br/>pending_human_approval"]
  G --> H((Person))
```

1. **Detect.** Each table and run of a day is held against its own past, and the report against the ledger. No alert is needed. Slow drifts are caught too.
2. **Investigate.** Everything that changed is a suspect and faces the same tests. One failed test clears it.
3. **Diagnose.** Each combination of undos predicts a total. The ledger says which prediction is believable. If the repair needs two undos, both are named.
4. **Say what isn't known.** If two repairs fit, the answer is "not settled", with the names that remain and the check that would settle it.
5. **Recommend.** At level 2: the smallest patch, its risk, the way back, and the checks for afterwards. Never applied.
6. **Stop.** Every run ends at `pending_human_approval`. After the repair, the same checks are run on fresh data.

## Results

New incidents, built from a seed after every rule was fixed. The first version of this project and the present one read the same folders.

<!-- table headline -->

| Of 663 incidents | First version | Now | First version, no ledger | Now, no ledger |
|---|---|---|---|---|
| Named the cause | 501 (75.6%) | 615 (92.8%) | 465 (70.1%) | 595 (89.7%) |
| Settled, and right | 311 | 415 | 311 | 275 |
| Settled, and wrong | 36 | 1 | 45 | 1 |
| Innocent change blamed | 44 | 0 | 44 | 10 |
| True cause cleared | 28 | 0 | 28 | 0 |
| Both of two causes named | 28 of 45 | 39 of 45 | 28 of 45 | 29 of 45 |
| Crashes | 0 | 0 | 0 | 0 |
| Secrets shown | 0 | 0 | 0 | 0 |

<!-- end -->

Where the difference comes from:

<!-- table origin -->

| Kinds of incident | Incidents | First version right | Now right | First version settled and wrong | Now settled and wrong |
|---|---|---|---|---|---|
| Those the first version was built with | 450 | 413 | 435 | 1 | 1 |
| Added after its audit: legitimate changes, real project, one kind of row, reworded by model | 213 | 88 | 180 | 35 | 0 |

<!-- end -->

- On the kinds of incident it was built with, the first version does nearly as well. What is gained there are reworded outages, and we knew their texts. The real gain is in what its audit found missing: an honest change on the same day, real projects, damage to one kind of row.
- **Change and error in unrelated words are still the weak spot:** of 36 such texts that nobody had read, 14 led to the cause, always as a lead with low confidence.
- *Settled* means stated with MEDIUM or HIGH confidence. *Innocent change blamed* counts a harmless change that is named at any confidence.
- **All incidents are built by us.** They are new incidents, not new kinds of failure, and there is no outside data yet. Expect lower numbers on a real platform.
- **Other formats and Google Cloud** are measured apart from this table, because the first version can't read them: [docs/benchmarks.md](docs/benchmarks.md#the-same-incidents-in-other-formats).
- Every wrong answer, results by group and by test, chances, speed, language models and the measuring plan: [docs/benchmarks.md](docs/benchmarks.md).

## The brief's eleven rules

| # | Rule | Where | Checked by |
|--:|---|---|---|
| 1 | Read-only | The database itself opens the warehouse in read-only mode; DuckDB's own parser lets only one `SELECT` through (`secant_court/sqlguard.py`); read-only mounts in Docker; on top, tools limited to reading verbs (`tools/readonly_proxy.py`) | `tests/test_readonly.py`, `tests/test_repair_engine.py`; the project folder is compared byte by byte before and after |
| 2 | Human approval | `service/review.py`, `agent/gate.py`; no route or button applies anything | `tests/test_service.py`, `tests/test_merge.py` |
| 3 | No hard-coding | `playbooks/`, suspects come from the evidence | `tests/test_no_hardcoding.py`, `tests/test_merge.py` |
| 4 | Evidence behind every claim | `claims/renderer.py`, `secant_court/claims.py` | `tests/test_citations.py`, `tests/test_agent_safety.py` |
| 5 | Framework and playbooks | `playbooks/`, [docs/adding_a_failure_class.md](docs/adding_a_failure_class.md) | `tests/test_playbooks.py` |
| 6 | Untrusted data | `dual_llm/`, `guardrails/injection_guard.py` | `tests/test_injection.py`, `tests/test_agent_safety.py` |
| 7 | Sensitive data masked | `guardrails/redactor.py`, `config/redaction_patterns.yaml` | `tests/test_redaction.py`, `tests/test_service.py` |
| 8 | Honest uncertainty | `secant_court/decide.py`, `next_step.py`, `belief.py` | `tests/test_no_ledger.py`, `tests/test_uncertainty.py` |
| 9 | Time and cost | `config/budgets.yaml`, `usage.json` in every output | [docs/usage_declaration.md](docs/usage_declaration.md) |
| 10 | Reproducible | No randomness in the engine; code hash in every package | `tests/test_merge.py` |
| 11 | Own work, licences | [THIRD_PARTY.md](THIRD_PARTY.md), [docs/research.md](docs/research.md) | |

**Levels.** Level 1 (default) finds the cause and leaves `remediation_recommendation` empty. `--level 2` or `SECANT_LEVEL=2` prepares the plan as well.

## What it can't do

- Replay needs tables DuckDB can read. Side effects, streams and other SQL dialects are reported as not tested.
- Without a ledger nothing reaches HIGH, and a changed query stays a lead: nobody can say which of the two numbers is right.
- Two suspicious edits to one job on one day, or a fault that slept until something else woke it, often stay unsettled.
- Something slightly unusual upstream can take the blame for a failure further down. That is the one settled answer of 663 that was wrong: [every wrong answer](docs/benchmarks.md#every-wrong-settled-answer).
- One service process per data folder.

## Documents

| For | Read |
|---|---|
| Understanding all of it | [Technical dossier](docs/secant_dossier.pdf): architecture, workflow, engine, security, results. Also [as a page](docs/secant_dossier.html) |
| Running it | [Setup](docs/setup.md), [demo script](docs/demo.md), [runbook](docs/runbook.md) |
| Checking it | [Design in four pages](docs/design_document.pdf), [benchmarks](docs/benchmarks.md), [testing](docs/testing.md), [questions and answers](docs/questions.md), [slides](docs/secant_slides.pdf) |
| Building on it | [Architecture](docs/architecture.md), [features](docs/features.md), [API](docs/api.md), [database](docs/database.md), [adding a failure class](docs/adding_a_failure_class.md) |
| Its sources | [Research and data](docs/research.md), [third-party software](THIRD_PARTY.md) |
| How it got here | [Audit of the first version](docs/01_project_intelligence_report.md), [plan](docs/02_transformation_plan.md), [ledger of changes](docs/transformation_ledger.md) |

## Folders

```text
ingest/        reads a project or an incident in any format, finds the odd day, freezes the evidence
secant_court/  the engine: suspects, tests, replay, verdict, remedy
agent/         order of work, evidence collection, approval package
tools/         eight read-only connectors behind one proxy
harness/       budgets, loop breaker, tool lock, closure gate
claims/  guardrails/  dual_llm/     sentences from evidence, masking, optional model
service/  web/  report/             API and database, console, the page as one file
playbooks/     one YAML file per failure class
demo/  bench/  bundles/  tests/     a company to break, incidents with answers, samples, tests
```

MIT licence. Repository: [github.com/adhityachidambaram/secant](https://github.com/adhityachidambaram/secant)
