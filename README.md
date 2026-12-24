<div align="center">

# Secant

### Root cause by experiment, not by suspicion

**An agentic incident intelligence framework for data platforms.**<br>
It investigates a wrong number, undoes the suspects on a read-only copy,<br>
and names only the cause that the repair can't do without.

[![checks](https://github.com/adhityachidambaram/secant/actions/workflows/ci.yml/badge.svg)](https://github.com/adhityachidambaram/secant/actions/workflows/ci.yml)

**[Idea](#the-idea)** &nbsp;|&nbsp; **[Results](#results)** &nbsp;|&nbsp; **[Workflow](#what-it-does)** &nbsp;|&nbsp; **[Architecture](#architecture)** &nbsp;|&nbsp; **[Research](#research)** &nbsp;|&nbsp; **[Tech stack](#tech-stack)** &nbsp;|&nbsp; **[Quick start](#quick-start)** &nbsp;|&nbsp; **[Documents](#documents)**

Team **Goofygenhacks**, IITM FedEx SMART Center Hackathon, Shaastra 2027

</div>

---

## The problem

**Every job is green, and the revenue is wrong. Ten things changed that day.**

- Monitoring says *that* a number is off. It doesn't say *what did it*.
- The loudest error is often only a symptom, and the nearest change is often innocent.
- A confident wrong answer is worse than none: somebody rolls back the wrong commit.

## The idea

> ### Take the suspect out. Build the report again. Does the number come back?

| What is usually asked | What Secant asks |
|---|---|
| What changed just before? | Would the number be right if this change had never happened? |
| Which error is the loudest? | Which change can the repair not do without? |
| What does the model think? | What does the rebuilt report say, next to an independent ledger? |

- **An experiment, not a guess.** What can be undone is undone, alone and in combination, with the platform's own queries on a copy.
- **Innocent changes stay innocent.** An honest price rise on the same day moves the number too. The ledger already includes it, so Secant leaves it alone.
- **A language model can't convict.** It may name suspects. Everything works without one.
- **"I can't tell" is an answer.** If two repairs fit, both names stay, with the check that would settle it.

## Results

<!-- table glance -->

| Measured | Result |
|---|---|
| Cause named, on new incidents built by us | **615 of 663** (92.8%) |
| The same without a ledger | **595 of 663** (89.7%) |
| Sure of itself and wrong | **1 of 663** |
| Innocent change blamed, with a ledger and without | **0** and **10** |
| True cause cleared, with a ledger and without | **0** and **0** |
| Google Cloud faults, cause named | **40 of 40** |
| **Outside data:** faulty service named first, on failures from the public set RCAEval | **87 of 125** (69.6%) |
| Automatic tests | **612 passed**, 0 failed |

<!-- end -->

The tables here are filled from the files in [`docs/results`](docs/results), and a test fails if they differ. How it was measured, and what speaks against us: [Research](#research).

### Before and after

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

- *Settled* means stated with MEDIUM or HIGH confidence. *Innocent change blamed* counts a harmless change named at any confidence.
- On the kinds of incident it was built with, the first version does nearly as well. The real gain is in what its audit found missing: an honest change on the same day, real projects, damage to one kind of row.
- **Weakest spot:** a change and an error that share no words. Of 36 such texts that nobody had read, 14 led to the cause, always at low confidence.

### On data we didn't make

[RCAEval](https://zenodo.org/records/14590730) is a public set of failures injected into running microservices. We downloaded one part, Online Boutique, after the engine was frozen, and scored it without changing a rule. Only our file reader was corrected first: some rows had no time, and some files had the time column twice.

<!-- table outside -->

| Of 125 failures | Named first | Among the first three | Avg@5 |
|---|---|---|---|
| Guessing | 7.5% | 22.4% | 0.224 |
| BARO, our copy of the published rule | 23 (18.4%, 11 to 26) | 106 (84.8%) | 0.696 |
| Secant, its telemetry part | 87 (69.6%, 58 to 80) | 117 (93.6%) | 0.888 |

<!-- end -->

- **What it tests:** only the part of Secant that reads measurements. These failures have no queries, no ledger and no history of changes, so nothing can be replayed.
- **What it doesn't test:** the replay, and data pipelines. No outside set for those has been run.
- **BARO** is our copy of the published rule, fed as its authors' code does it. We found no published number for this part to check our copy against.
- In brackets: the share, and the range it could lie in. The range resamples the 25 pairs of service and fault, because repeated runs are alike.

Every group, every wrong answer, speed and language models: [benchmarks](docs/benchmarks.md).

## What it does

| Stage | What happens | What comes out |
|---|---|---|
| **1.&nbsp;Observe** | Every table and run of a day is held against its own past, and the report against the ledger. No alert is needed. Slow drifts are caught too | Real or false alarm, severity, first affected component |
| **2.&nbsp;Investigate** | A playbook steers the search through logs, metrics, metadata, configuration, run history and code. Every change, failed job and shared dependency becomes a suspect | Frozen evidence, each item with an id |
| **3.&nbsp;Diagnose** | All suspects face the same tests. What can be undone is undone on the copy | Cause, causal chain, confidence, evidence behind every sentence |
| **4.&nbsp;Recommend** | At level 2, the smallest repair is prepared and tried on the copy | Patch, risk, affected tables, validation, way back |
| **5.&nbsp;Stop** | Every run ends at `pending_human_approval` | A person approves, rejects or sends it back. Secant applies nothing |

- **Nine failure classes** have a playbook: pipeline, schema, SQL, cloud service, access, configuration, rate limits and dependencies, data quality, code. One more handles the unknown. A new class is one YAML file.
- **After the repair,** the checks written before it run again on fresh data.

## Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture_dark.svg">
  <img alt="The platform is only read. Secant freezes the evidence; the agent collects it; the court lists every suspect, tests each, undoes it on a read-only copy and holds the result against the ledger; an optional language model may name suspects. The approval package goes to a person, where Secant stops. The person carries out the plan, and Secant checks the fix." src="docs/assets/architecture_light.svg" width="100%">
</picture>

### Six decisions that shape it

| Decision | Why |
|---|---|
| **The verdict is computed, not generated** | The same evidence gives the same answer. The engine has no randomness, and every package carries the mark of the code that wrote it |
| **Read-only in four layers** | The database opens read-only, DuckDB's own parser lets a single `SELECT` through, the container mounts the project read-only, and the tools know only reading verbs |
| **Two models, each half blind** | The planner sees handles and never a text. The reader sees masked text and has no tools. An order planted in a log reaches nobody who could carry it out |
| **No evidence, no sentence** | Every claim is filled in from stored evidence. A missing id turns it `UNVERIFIED` |
| **Confidence has a ceiling** | HIGH needs a ledger, no rival left and every claim verified. A stage that breaks lowers it |
| **Secant can't approve itself** | Approval takes a signed-in role, a one-time ticket, opened evidence and the exact plan. Not even an admin can approve |

### The parts

| Part | Its job | May touch |
|---|---|---|
| `ingest/` | Reads a project or an incident in any format, finds the odd day, freezes the evidence | Platform: read |
| `agent/`, `harness/` | Order of work, playbook, evidence, budgets, loop breaker, closure gate | Eight tools that only read |
| `secant_court/` | Suspects, tests, replay, verdict, remedy, checks after the fix | Evidence: read |
| `dual_llm/` | Optional model: a planner without text, a reader without tools | Model provider, masked text only |
| `claims/`, `guardrails/` | Sentences from evidence, masking of secrets, detection of planted orders | Nothing |
| `service/`, `web/`, `report/` | API, accounts, reviews, audit log, console, and the approval page as one file | Their own data folder |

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
| Rank services by how far they left their own past | Pham et al., BARO, [2405.09330](https://arxiv.org/abs/2405.09330) | `telemetry.py`, and the baseline above |

- **What is ours is the combination:** the repair that restores an independent ledger decides, on a read-only copy, with checked confidence and a human gate. No single part is new.
- **What speaks against us:** Bi and Zhang, [2610.35767](https://arxiv.org/abs/2610.35767), find that mid-sized models with simple tools beat hand-built agents on microservice failures. Our answer is narrower: whoever approves a rollback needs a proof, and a replay is one. Where nothing can be replayed, our advantage is small.

**How we measure**

- **Frozen first, scored after.** Every result file carries the mark of the engine that made it.
- **Unused seed.** The seeds seen while building are listed, and never quoted as results.
- **Paired.** Both versions read the same incidents; exact McNemar test, and ranges that resample whole failure families.
- **Losses are published.** Every settled wrong answer is listed and explained.

Sources, closest prior work and data: [research](docs/research.md). Method and all tables: [benchmarks](docs/benchmarks.md).

## Tech stack

| Layer | Built with | Why |
|---|---|---|
| Language | Python 3.13, Pydantic v2 | Typed evidence, checked at every border |
| Replay engine | DuckDB | Runs the real queries on a copy, and its parser guards them |
| Service | FastAPI, Uvicorn | Typed API with a machine-readable description |
| Storage | SQLite with WAL and FTS5 | One file, and ranked search over past incidents |
| Console | HTML, CSS, plain ES modules | No build step, nothing loaded from other sites |
| Approval page | Jinja2 | One file that opens without a server |
| Playbooks and settings | YAML | A new failure class needs no code |
| Language model, optional | Gemini, or a local model through Ollama | Never needed for a verdict |
| Benchmark | NumPy, scikit-learn, our own statistics | Not part of a running Secant |
| Delivery | Docker, GitHub Actions | Read-only container; every push runs all tests on Linux |
| Quality | pytest, Ruff | Tests also compare the documents with the code |

## Quick start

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

The first line makes `.venv` and checks every part once. The second starts the demo. Wherever a document says `python`, it means the one in `.venv`.

1. A small parcel company starts, with twelve quiet nights behind it. The console opens at `http://localhost:8460`.
2. Type `break discount`, then `night`. Secant isn't told anything; it finds the day by itself.
3. Open the incident, read the evidence, approve or reject. Type `fix`, and let Secant check the repair.

Or break it your own way: edit a file in the company's `models/`, commit, type `night`. One incident without a browser:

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
- **No ledger, no warehouse, no metrics?** It still runs, says what is missing, and stays at LOW or MEDIUM.

A whole project, watched every night, needs one file, `secant.yaml`, and read access: [setup](docs/setup.md#your-own-project).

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

- **Prove without a ledger.** Then nothing reaches HIGH, and a changed query stays a lead: nobody can say which of the two numbers is right.
- **Replay everything.** It needs tables DuckDB can read. Side effects, streams and other SQL dialects are reported as not tested.
- **Connect to a live cloud.** Git and a DuckDB warehouse are read live. Google Cloud is read from its exports.
- **Untangle every pair.** Two suspicious edits to one job on one day, or a fault that slept until something else woke it, often stay unsettled.
- **Always resist a loud neighbour.** Something slightly unusual upstream can take the blame for a failure further down. That is the one settled answer that was wrong: [every wrong answer](docs/benchmarks.md#every-wrong-settled-answer).

**Next, proposed and not built:** read-only connectors for live BigQuery and Cloud Logging, incidents written by people outside the team, and replay on other SQL engines.

## Documents

| For | Read |
|---|---|
| Understanding all of it | [Technical dossier](docs/secant_dossier.pdf): architecture, workflow, engine, security, results. Also [as a page](docs/secant_dossier.html) |
| Running it | [Setup](docs/setup.md), [demo script](docs/demo.md), [runbook](docs/runbook.md) |
| Checking it | [Design in four pages](docs/design_document.pdf), [benchmarks](docs/benchmarks.md), [testing](docs/testing.md), [questions and answers](docs/questions.md), [slides](docs/secant_slides.pdf) |
| Building on it | [Architecture](docs/architecture.md), [features](docs/features.md), [API](docs/api.md), [database](docs/database.md), [adding a failure class](docs/adding_a_failure_class.md) |
| Its sources | [Research and data](docs/research.md), [third-party software](THIRD_PARTY.md) |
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
service/  web/  report/             API and database, console, the page as one file
playbooks/     one YAML file per failure class
demo/  bench/  bundles/  tests/     a company to break, incidents with answers, samples, tests
```

</details>

MIT licence. Repository: [github.com/adhityachidambaram/secant](https://github.com/adhityachidambaram/secant)
