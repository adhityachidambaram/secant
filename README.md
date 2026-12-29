<div align="center">

# Secant

### Root cause by experiment, not by suspicion

**An agentic incident intelligence framework for data platforms.**<br>
It investigates a wrong number, undoes the suspects on a read-only copy,<br>
and shows which cause the repair can't do without.

[![checks](https://github.com/adhityachidambaram/secant/actions/workflows/ci.yml/badge.svg)](https://github.com/adhityachidambaram/secant/actions/workflows/ci.yml)
![Python 3.13](https://img.shields.io/badge/python-3.13-3b6ea5)
![Platform access: read-only](https://img.shields.io/badge/platform_access-read--only-2e7d5b)
![Sign-off: a person](https://img.shields.io/badge/sign--off-a_person-b4283c)
![MIT licence](https://img.shields.io/badge/licence-MIT-5c6b64)

**[What it is](#what-secant-is)** &nbsp;|&nbsp; **[What it does](#what-it-does)** &nbsp;|&nbsp; **[Architecture](#architecture)** &nbsp;|&nbsp; **[Method](#how-a-cause-is-convicted)** &nbsp;|&nbsp; **[Results](#results)** &nbsp;|&nbsp; **[Research](#research)** &nbsp;|&nbsp; **[Tech stack](#tech-stack)** &nbsp;|&nbsp; **[Quick start](#quick-start)**

Team **Goofygenhacks**, IITM FedEx SMART Center Hackathon, Shaastra 2027

</div>

---

## Level 2 evaluation

[Live demo video](https://drive.google.com/file/d/11E_2nritDPhpfJhc_z0GwZ5xOKQJUkxT/view/) · [Round 10c follow-up and known limitations](docs/round10c/README.md) · [Prior benchmark results](docs/round10c/results.json)

Use this directory as the project root. The reports in `level2/` were regenerated with the current engine. Run `python -m bench.submission` to check local review links, the engine identifier, the submission files and the integrity of all 20 reports. See the [judging walkthrough](docs/judging.md).

### Submission deliverables

| # | Deliverable | Location |
|---|---|---|
| 1 | Presentation | [docs/secant_slides.pdf](docs/secant_slides.pdf) · [docs/secant_slides.pptx](docs/secant_slides.pptx) |
| 2 | Source Code | [github.com/adhityachidambaram/secant](https://github.com/adhityachidambaram/secant) |
| 3 | README | [README.md](README.md) · [docs/setup.md](docs/setup.md) |
| 4 | Demonstration Video | [Live demo video](https://drive.google.com/file/d/11E_2nritDPhpfJhc_z0GwZ5xOKQJUkxT/view/) · [docs/secant_demo.mp4](docs/secant_demo.mp4) |
| 5 | Sample Incident Inputs | [level2/inputs/](level2/inputs/) |
| 6 | Generated Outputs | [level2/reports/](level2/reports/) · [level2/index.html](level2/index.html) |
| 7 | Technical Design Document | [docs/design_document.pdf](docs/design_document.pdf) · [docs/design_document.md](docs/design_document.md) |
| 8 | Usage Declaration | [docs/usage_declaration.md](docs/usage_declaration.md) |

[Submission guide](level2/README.md) · [Measured results](level2/results.json) · [Approval schema](level2/approval.schema.json)

After extraction, open `level2/index.html` to inspect all 20 reports. Run the following from the repository root after installing the dependencies.

```sh
python -m agent --level 2 --bundle level2/inputs/03_sql_change --out runs/review
python -m agent.review --package runs/review/approval_package.json
```

The [Level 2 guide](level2/README.md) distinguishes replayed results, manual checks and unresolved leads. The larger diagnosis benchmarks [below](#results) were measured on the engine in this repository. Only the blind test keeps the engine it was frozen with. The sample packages in `outputs/` come from an earlier build.

## What Secant is

**Every job is green, and the revenue is wrong. Ten things changed that day. Which one did it?**

Secant answers that with an experiment. It collects the evidence and lists everything that could have done it. Then it puts each suspect on trial: it takes the change out on a read-only copy, builds the report again with the platform's own queries, and holds the result against an independent ledger. A person receives the cause, the proof, the smallest repair and the way back, and decides.

> ### Take the suspect out. Build the report again. Does the number come back?

| What is usually asked | What Secant asks |
|---|---|
| What changed just before? | Would the number be right if this change had never happened? |
| Which error is the loudest? | Which change can the repair not do without? |
| What does the model think? | What does the rebuilt report say, next to an independent ledger? |

- **Proof by replay.** What can be undone is undone, alone and in combination.
- **Innocent changes stay innocent.** An honest price rise on the same day moves the number too. The ledger already includes it, so Secant leaves it alone.
- **The verdict is computed.** The same evidence gives the same answer. A language model may name suspects, but it can't convict one, and everything works without it.
- **Evidence behind every sentence.** Each claim points at a stored record that a reader can open.
- **Read-only from end to end.** Secant investigates and proposes. A person signs off and carries out the plan.

## What it does

| Stage | What happens | What comes out |
|---|---|---|
| **1.&nbsp;Observe** | Every table and run of a day is held against its own past, and the report against the ledger. No alert is needed. Slow drifts are caught too | Real or false alarm, severity, first affected component |
| **2.&nbsp;Investigate** | A playbook steers the search through logs, metrics, metadata, configuration, run history and code. Every change, failed job and shared dependency becomes a suspect | Frozen evidence, each item with an id |
| **3.&nbsp;Diagnose** | All suspects face the same tests. What can be undone is undone on the copy | Cause, causal chain, confidence, evidence behind every sentence |
| **4.&nbsp;Recommend** | At level 2, the smallest repair is prepared and tried on the copy | Patch, risk, affected tables, validation, way back |
| **5.&nbsp;Stop** | Every run ends at `pending_human_approval` | A person approves, rejects or sends it back. Secant applies nothing |

| Built in | What it means |
|---|---|
| **Watches by itself** | It learns from healthy days what is normal for each table, and finds the odd day without an alert |
| **Reads any format** | JSON, YAML, CSV, plain logs, `git log`, SQL, notes, DuckDB, Parquet, Google Cloud's exports, and zips of these |
| **Follows a slowdown to its source** | With nothing but measurements of services, it tells the one that holds the fault from those that only wait for it |
| **Nine failure classes, and one for the unknown** | Pipeline, schema, SQL, cloud service, access, configuration, rate limits and dependencies, data quality, code. A new class is one YAML file |
| **Knows what to ask next** | When two repairs fit, both names stay, and Secant names the check that would settle it |
| **Checks the fix** | The checks are written before the repair, and run on fresh data after it |
| **Five dashboards for the team** | Command Center, Monitoring, Investigations, Fix and Approve, Proof and Admin, with the rest as tabs. War Room for each incident, causal graph, evidence explorer, replay lab, repair plan, approval console and benchmark lab, with every investigation shown live |
| **Accounts and audit** | Viewer, investigator, approver and admin, with an audit log chained by keyed hashes |
| **Memory** | Ranked search over playbooks and decided incidents |

## Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture_dark.svg">
  <img alt="The platform is only read. Secant freezes the evidence; the agent collects it; the court lists every suspect, tests each, undoes it on a read-only copy and holds the result against the ledger; an optional language model may name suspects. The approval package goes to a person, where Secant stops. The person carries out the plan, and Secant checks the fix." src="docs/assets/architecture_light.svg" width="100%">
</picture>

### Six decisions that shape it

| Decision | How it works |
|---|---|
| **The verdict is computed, not generated** | The engine has no randomness, and every package carries the mark of the code that wrote it |
| **Read-only in four layers** | The database opens read-only, DuckDB's own parser lets a single `SELECT` through, the container mounts the project read-only, and the tools know only reading verbs |
| **Two models, each half blind** | The planner sees handles and never a text. The reader sees masked text and has no tools. An order planted in a log reaches nobody who could carry it out |
| **No evidence, no sentence** | Every claim is filled in from stored evidence. A missing id turns it `UNVERIFIED` |
| **Confidence is earned** | HIGH needs a ledger, no rival left and every claim verified |
| **A person decides** | Approval takes a signed-in approver, a one-time ticket, opened evidence and the exact plan. Secant can't approve itself, and neither can an admin |

### The parts

| Part | Its job | May touch |
|---|---|---|
| `ingest/` | Reads a project or an incident in any format, finds the odd day, freezes the evidence | Platform: read |
| `agent/`, `harness/` | Order of work, playbook, evidence, budgets, loop breaker, closure gate | Eight tools that only read |
| `secant_court/` | Suspects, tests, replay, verdict, remedy, checks after the fix | Evidence: read |
| `dual_llm/` | Optional model: a planner without text, a reader without tools | Model provider, masked text only |
| `claims/`, `guardrails/` | Sentences from evidence, masking of secrets, detection of planted orders | Nothing |
| `service/`, `frontend/`, `report/` | API, accounts, reviews, audit log, console, and the approval page as one file | Their own data folder |

In depth: [architecture](docs/architecture.md), [API](docs/api.md), [database](docs/database.md).

## How a cause is convicted

**First the cheap tests.** Did it happen before the alert? Does it feed the report? Did healthy runs follow it? Is its output unusual, or its error new? Do others that share it fail the same way? One failed test clears a suspect.

**Then the experiment.** Every combination $W$ of up to three undos is a possible world. The report rebuilt in it says $R_W$, and the ledger says $L$:

```math
b(W) \;\propto\; P(W)\, \cdot\, S(W)\, \cdot\, f\!\left(\frac{|R_W - L|}{|L|}\right)
\qquad\qquad
g(c) \;=\; \sum_{W \ni c} b(W)
```

- $P$ prefers fewer faults. $S$ asks whether the tables left alone look sound. $f$ is the fit to the ledger, whose own noise is measured on healthy days.
- $g(c)$ is the belief that change $c$ is at work, over all worlds that need it taken out.

| $g(c)$ | Verdict |
|---|---|
| 0.90 or more | A cause. The repair can't do without it |
| 0.05 or less | Cleared, even if undoing it moves the number |
| Between | Not settled. The next check is the one that removes the most uncertainty, in bits |

**The copy is on trial too.** If it can't rebuild a healthy day, nothing it says counts as proof.

## Results

<!-- table glance -->

| Measured | Result | On |
|---|---|---|
| Cause named | **613 of 663** (92.5%) | New incidents, built by us from a seed never used before |
| Cause named without a ledger | **582 of 663** (87.8%) | The same incidents, with the ledger taken away |
| Right when it was sure | **411 of 411** | The same incidents, with the ledger: answers at MEDIUM or HIGH confidence |
| Innocent changes blamed | **2 of 663** | The same incidents, with the ledger |
| Cause named from cloud logs | **40 of 40** | Faults of 8 kinds, written by us in Google Cloud's formats |
| Faulty service named first | **362 of 375** (96.5%) | Public failures in three systems, from RCAEval, measurements only. The ranking rule was developed on them |
| Faulty service named first, blind | **86 of 90** (95.6%) | More public failures in one of these systems, with the rule frozen before they were downloaded. Repeated with the current code: 86 of 90 |
| Faulty service named, new kinds of failure | **25 of 28** (89.3%) | Small systems recorded by us, with four kinds of failure that were new to Secant when the test was written. Without any alert: 22 of 28 |
| Automatic tests passed | **951 of 951** | Run again by GitHub on every push |

<!-- end -->

The table is filled from the files in [`docs/results`](docs/results), and a test fails if they differ. Method and all tables: [benchmarks](docs/benchmarks.md).

## Research

**The claim we test:** a cause is what the repair can't do without, and that can be computed by replaying the platform's own queries against an independent number.

| Idea | From | In Secant |
|---|---|---|
| A cause is minimal: take a part away and the effect isn't explained | Halpern and Pearl, 2005, [cs/0011012](https://arxiv.org/abs/cs/0011012) | `repair.py` decides by it |
| Search a stack of changes by halves | Zeller and Hildebrandt, IEEE TSE 2002 | One edit found among up to 64 |
| Small excesses add up (CUSUM) | Page, Biometrika 1954 | Slow drifts that no single day shows |
| A list that holds the truth at a chosen rate | Angelopoulos and Bates, [2107.07511](https://arxiv.org/abs/2107.07511) | The names to look at when nothing is settled |
| Compare what is stated with what is true | Guo et al., ICML 2017, [1706.04599](https://arxiv.org/abs/1706.04599) | Stated chances are checked on failure families never seen |
| Keep the plan and untrusted data apart | Debenedetti et al., CaMeL, [2503.18813](https://arxiv.org/abs/2503.18813) | `dual_llm/` |
| Compare every service with its own past | Pham et al., BARO, [2405.09330](https://arxiv.org/abs/2405.09330) | `telemetry.py`, which also tells the faulty service from those that wait for it |

**What is ours is the combination:** the repair that restores an independent ledger decides, on a read-only copy, with checked confidence and a human gate.

**How we measure**

- **Frozen first, scored after,** for every result on incidents. Each file carries the mark of the engine that made it.
- **Fresh incidents.** Results come from a seed that was never used while building.
- **Paired.** Versions are compared on the same incidents, with an exact McNemar test and ranges that resample whole failure families.
- **Repeatable.** Every number comes from a file in the repository, and [the commands](docs/benchmarks.md#run-it-again) measure it again.

Sources and data: [research](docs/research.md).

## Tech stack

| Layer | Built with | Why |
|---|---|---|
| Language | Python 3.13, Pydantic v2 | Typed evidence, checked at every border |
| Replay engine | DuckDB | Runs the real queries on a copy, and its parser guards them |
| Finding the start | NumPy | Sees from the readings alone when a service left its usual range |
| Service | FastAPI, Uvicorn | Typed API with a machine-readable description |
| Storage | SQLite with WAL and FTS5 | One file, and ranked search over past incidents |
| Console | React, TypeScript, Tailwind CSS, React Flow, Recharts | Typed against the API; built once, nothing loaded from other sites |
| Approval page | Jinja2 | One file that opens without a server |
| Playbooks and settings | YAML | A new failure class needs no code |
| Language model, optional | Gemini, or a local model through Ollama | Never needed for a verdict |
| Benchmark | scikit-learn, our own statistics | Not part of a running Secant |
| Delivery | Docker, GitHub Actions | Read-only container; every push runs all tests on Linux |
| Quality | pytest, Ruff, Vitest, Playwright | Tests also compare the documents with the code |

## Quick start

Needs Python 3.13 and Git.

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File setup.ps1
.venv\Scripts\python -m demo.web
```

```bash
# Linux, macOS
./setup.sh
.venv/bin/python -m demo.web
```

The first line makes `.venv` and checks every part once. The second starts the demo. Wherever a document says `python`, it means the one in `.venv`.

1. A small parcel company starts, with twelve quiet nights behind it. The console opens at `http://localhost:8470`, without a sign-in.
2. Click a fault, for example "A price rise hides a bug". Secant isn't told anything; you watch it find the cause.
3. Open the War Room, read the evidence, approve or reject. Play the engineer, and let Secant check the repair.

Or break it your own way with `python -m demo.live`: edit a file in the company's `models/`, commit, type `night`. One incident without a browser:

```bash
python -m agent --bundle bundles/full_03_sql_error --out outputs/try --level 2
```

### Your incident, in your format

```bash
python -m agent --bundle path/to/your/incident --out outputs/yours     # a file, a folder or a zip
python -m ingest read --bundle path/to/your/incident                   # only shows how it was understood
python -m agent --bundle tests/handwritten/a_note --out outputs/a_note  # try it: a colleague's note, nothing else
```

- **No format to follow.** JSON, JSON Lines, YAML, CSV, plain logs, `git log` with diffs, SQL files, Markdown notes, DuckDB and Parquet files, and zips of these. Records are recognised by what they hold, not by their names.
- **Google Cloud's own exports** are read as they are: Cloud Logging and audit logs, BigQuery jobs, Airflow task instances from Composer, Cloud Monitoring incidents, Service Health events.
- **Nothing is guessed silently.** Every package lists what was understood, what was assumed and what was not used. A field that looks like the answer is never read.

A whole project, watched every night, needs one file, `secant.yaml`, and read access: [setup](docs/setup.md#your-own-project).

## The brief's eleven rules

<details>
<summary><b>Rule by rule: where it lives, and what checks it</b></summary>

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

</details>

**Levels.** Level 1 (default) finds the cause and leaves `remediation_recommendation` empty. `--level 2` or `SECANT_LEVEL=2` prepares the plan as well.

## Documents

| For | Read |
|---|---|
| Understanding all of it | [Technical dossier](docs/secant_dossier.pdf): architecture, workflow, engine, security, results. Also [as a page](docs/secant_dossier.html) |
| Running it | [Setup](docs/setup.md), [demo script](docs/demo.md), [runbook](docs/runbook.md), [live readings of servers](docs/live_signals.md) |
| Checking it | [Design document](docs/design_document.pdf), [benchmarks](docs/benchmarks.md), [testing](docs/testing.md), [questions and answers](docs/questions.md), [slides](docs/secant_slides.pdf) |
| Building on it | [Architecture](docs/architecture.md), [features](docs/features.md), [API](docs/api.md), [database](docs/database.md), [adding a failure class](docs/adding_a_failure_class.md) |
| Its sources | [Research and data](docs/research.md), [incident research](SECANT_RESEARCH/README.md), [third-party software](THIRD_PARTY.md) |
| How it got here | [Audit of the first version](docs/01_project_intelligence_report.md), [plan](docs/02_transformation_plan.md), [ledger of changes](docs/transformation_ledger.md) |

<details>
<summary><b>Folders</b></summary>

```text
ingest/        reads a project or an incident in any format, finds the odd day, freezes the evidence
secant_court/  the engine: suspects, tests, replay, verdict, remedy
agent/         order of work, evidence collection, approval package
tools/         eight read-only connectors behind one proxy
harness/       budgets, loop breaker, tool lock, closure gate
claims/  guardrails/  dual_llm/     sentences from evidence, masking, optional model
service/  report/                  API and database, the page as one file
collector/     one file for a watched server, sends its load to the service
frontend/  web/                    the console: its source, and the built pages that are served
playbooks/     one YAML file per failure class
demo/  bench/  bundles/  tests/     a company to break, incidents with answers, samples, tests
SECANT_RESEARCH/                   published incidents, rebuilt failures, outside data, scores
```

</details>

MIT licence. Repository: [github.com/adhityachidambaram/secant](https://github.com/adhityachidambaram/secant)
