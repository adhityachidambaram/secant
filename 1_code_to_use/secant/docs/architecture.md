# Architecture

Secant looks at a data platform, explains why a number is wrong, prepares the repair, and stops for a person. It never changes the platform.

**The one idea behind the design:** a suspect is not convicted because it looks guilty. Secant takes the change out again on a read-only copy, builds the report anew, and compares the result with an independent number. A language model may propose suspects. It can't convict one.

## 1. Before and after

The first version, as audited in [01_project_intelligence_report.md](01_project_intelligence_report.md):

```mermaid
flowchart LR
  B[Bundle on disk] --> P[team pipeline] --> M[merge]
  B --> C["Court, one 1,384-line module"] --> M
  X["p2/, a third engine"]:::dead
  M --> G[package] --> H[static page, typed reviewer name]
  classDef dead stroke-dasharray: 5 5
```

Now:

```mermaid
flowchart TB
  subgraph Platform["The platform, only ever read"]
    GIT[Git history] ~~~ WH[(DuckDB warehouse)] ~~~ REC[run list, logs, ledger, telemetry]
  end
  subgraph Secant
    ING["ingest/<br/>find the odd day, copy what a replay needs"]
    EV[["evidence folder<br/>frozen, one per day"]]
    AG["agent/<br/>observe, route, investigate, package"]
    CO["secant_court/<br/>list suspects, test, replay, decide"]
    LLM["dual_llm/ (optional)<br/>proposes, never decides"]
    SV["service/<br/>API, accounts, runs, reviews, audit"]
    DB[(SQLite)]
  end
  WEB["web/<br/>console"]
  PERSON((person))
  ANY["an incident in any format:<br/>JSON, CSV, logs, notes, Google Cloud exports"] -->|"read, with every assumption written down"| ING
  Platform -->|read| ING --> EV --> AG --> CO
  LLM -.->|suspects only| CO
  CO --> AG -->|approval package| SV
  SV <--> DB
  SV <--> WEB <--> PERSON
  PERSON -->|carries out the plan, outside Secant| Platform
```

| | First version | Now |
|---|---|---|
| Input | A prepared bundle with an alert in it | An incident in any format, or a project: Git, warehouse, run list, logs, ledger. No alert needed |
| Deciding rule | "Undoing it moved the total by 1%" | "The repair that restores the independent number can't do without it" |
| Two causes | One is named | Every cause the repair needs is named |
| Engines | Three, overlapping | One |
| A Court that breaks | Left the higher, unproven confidence standing | LOW, with "not tested" |
| Confidence | A map that said 90% where 71% was right | Learned, checked on failure families it never saw |
| Interface | Files | API, console with live progress, and the same page as a file |
| Approval | A typed name | Signed-in role, one-time ticket, evidence opened first, exact plan hash |
| After the fix | Nothing | The planned checks run on a new export |

The measured difference is in [benchmarks.md](benchmarks.md).

## 2. One incident, step by step

```mermaid
sequenceDiagram
  participant P as Platform
  participant I as ingest
  participant A as agent
  participant C as Court
  participant S as service
  participant H as Person
  S->>I: look at this business day
  I->>P: read Git, tables, runs, logs, ledger
  I->>I: compare the day with its own history and the ledger
  alt nothing unusual
    I-->>S: quiet
  else something is off
    I->>A: evidence folder
    A->>A: pick a playbook, collect evidence through the read-only proxy
    A->>C: hold court
    C->>C: list every suspect, test each, replay on the copy
    C-->>A: verdict, claims, next checks
    A-->>S: approval package, pending_human_approval
    H->>S: open the evidence, then approve, reject or send back
    H->>P: carry out the plan
    H->>S: check the fix
    S->>P: read the day again, run the planned checks
  end
```

1. **Find it.** `ingest/scan.py` holds every table and run of the day against its own past, and the report against the ledger. A slow drift is caught by adding up small daily excesses (CUSUM).
2. **Freeze it.** `ingest/export.py` writes one evidence folder: alert, jobs, runs, changes with their SQL before and after, logs, ledger, and a DuckDB file holding only the rows a replay needs.
3. **List suspects.** Every recorded change, every failed job, every shared dependency. Nothing is left out because it looks harmless.
4. **Test them.** Cheap tests first: time, lineage, output, novelty, siblings, precedent, inputs.
5. **Replay.** For each combination of undos and repairs that moves the number, the report is built again on the copy.
6. **Weigh.** Each combination is one possible world. The ledger says how believable it is. A suspect needed in nearly all belief is a cause; one needed in nearly none is cleared; anything between is "not settled".
7. **Say only what holds.** Every sentence is a template whose values come from stored evidence. No evidence, no sentence.
8. **Stop.** Every run ends at `pending_human_approval`.

## 3. Components

| Folder | Job | May touch |
|---|---|---|
| `ingest/` | Read a project, find unusual days, write evidence | Platform: read. Its own output folder: write |
| `secant_court/` | The deterministic engine: suspects, tests, replay, verdict, remedy, checks after the fix | Evidence folder: read |
| `agent/` | Order of work, playbook, evidence collection, package | Tools with `get`, `list`, `fetch`, `read`, `search` |
| `tools/` | Eight read-only connectors behind one proxy, pinned by hash | Evidence: read |
| `harness/` | Budgets, loop breaker, tool lock, closure gate, plan audit, trace check | Nothing |
| `claims/`, `guardrails/` | Sentences from evidence; masking of secrets; detection of planted instructions | Nothing |
| `dual_llm/` | Optional model: planner without raw text, reader without tools | The model provider, with masked text |
| `service/` | API, accounts, runs, reviews, audit, search | Its own data folder: write |
| `collector/` | One file for a watched server: reads its load and sends it to the service. Takes no orders | Only `/api/collect` |
| `frontend/` | Source of the console: React and TypeScript. `src/services` holds every request, `src/lib` what a page says, `src/components` and `src/pages` how it looks | The API |
| `web/` | The console as built from `frontend/`. Served as files, nothing loaded from outside | The API |
| `report/` | The approval page as one file | Nothing |
| `playbooks/` | One YAML file per failure class, shared by agent and Court | Nothing |
| `demo/` | The small company that is watched and broken. Not part of Secant | Its own folder |
| `bench/` | Incidents with known answers, scoring, statistics | Its own folder |

The engine's modules, in the order they work:

| Stage | Modules in `secant_court/` |
|---|---|
| Read the evidence | `bundle`, `clean`, `files`, `status`, `words`, `sqlguard`, `context` |
| Is it real, how bad | `observe`, `health`, `trend`, `tolerance` |
| Who could it be | `census`, `books`, `telemetry`, `signs` |
| Test and replay | `trial`, `undo`, `edits`, `replay`, `drift`, `mend`, `oddrows`, `contract` |
| Decide | `repair`, `explain`, `concerns`, `decide`, `belief`, `next_step`, `where` |
| Say it | `claims`, `say`, `package`, `remedy`, `verify` |

## 4. Who may do what

| Actor | Sees | Can do | Can't do |
|---|---|---|---|
| Planner model (P-LLM) | Opaque handles, tool names, step status | Order read-only calls | See a name or a text from the incident |
| Reader model (Q-LLM) | One masked text | Fill a fixed form; suggest which change fits which error | Call a tool, name a cause |
| Court | The evidence folder | Name a cause | Write, except to its own memory |
| Agent | Tool results, Court verdict | Build the package | Raise a confidence above the Court's |
| Viewer, investigator, approver, admin | See [api.md](api.md) | By role | An admin can't approve |

- Model proposals only reorder leads at LOW. `config/model_config.yaml` can let them reach MEDIUM; it is off.
- Without a model the whole system works. All published results are made without one unless a table says otherwise.

## 5. Data flow and trust

| Data | Trust | What happens to it |
|---|---|---|
| Logs, commit messages, tickets, source rows | Untrusted | Masked, scanned for planted instructions, kept as data |
| Results computed on the copy | Computed | Stored as evidence with an id and a hash |
| Ledger | Reference | Never adjusted; its own noise is measured on healthy days |
| Secrets and personal data | Sensitive | Replaced by `<REDACTED_KEY_1>` and the like, the same placeholder for the same value within one incident |

- Stored queries run only after DuckDB's own parser says they read and nothing else. The copy is opened READ_ONLY with outside access switched off and the configuration locked.
- `now()` and similar functions are pinned to the time of the incident. A query that would not repeat can never support HIGH.

## 6. Deployment

```mermaid
flowchart LR
  U[browser] -->|HTTPS| RP[your reverse proxy] --> S["secant container<br/>read-only root, no capabilities, user 10001"]
  S --> V[("/data<br/>secant.db, audit.key, evidence")]
  PR["/project, mounted read-only"] --> S
```

- One process, one SQLite file. A lock stops a second service from using the same folder.
- For one team this is enough: it runs a few investigations at once (`SECANT_WORKERS`), one per project.
- Setup and settings: [setup.md](setup.md). Tables: [database.md](database.md). Routes: [api.md](api.md).

## 7. Why each large change was necessary

| Change | Reason, found by measuring |
|---|---|
| Deciding rule replaced (`repair.py`) | An innocent launch on the same day as a bad edit was named the cause in 8 of 8 tries |
| Court split into modules, state per run | Six parallel runs mixed up their budgets. A server can't work like that |
| `p2/` removed | A second replay engine that the agent never called. Its metric contract lives on in `contract.py` |
| Parser instead of pattern for SQL | A pattern can't know what a statement does |
| Learned belief instead of the old map | Its unsettled answers promised 90%, and 64% were right |
| Service, database, console | Approvals and an audit trail need rules that files can't enforce |
| `ingest/` | Nothing could look at a real project |
| Placeholders of one kind | Two styles broke the link between the page and the evidence |

What was kept because it worked: the idea of the Court and its tests T1 to T7, the ledger as referee, the playbooks, the tool lock, the read-only proxy, the hash-chained trace, the generators and the red team.

## 8. Migration

| Old | New | How it was checked |
|---|---|---|
| `secant_court/court.py` | Same public names, small modules behind them | 326 frozen incidents, before and after |
| `p2/` | `secant_court/contract.py` | Its worked example is a test: 6050 + 3950 + 2000 |
| `agent/review.py` | Kept for single files; `service/review.py` for teams | Both refuse a changed package |
| `secant_court/playbooks/` | `playbooks/` | One schema, one set |
| Benchmark scripts | `bench/suite.py`, `bench/models.py` | Scores the old version too |

## 9. Limits of this design

- **Replay needs data.** Without a warehouse copy Secant falls back to timing, lineage and telemetry, and never goes above MEDIUM.
- **DuckDB only.** Other warehouses need an export to DuckDB or Parquet first. Queries in another dialect may not replay; they are then reported as not tested.
- **Ingest reads the main schema**, takes commit time as deploy time, and resolves dbt's `ref`, `source` and `config`, not custom macros.
- **An unfamiliar format costs answers.** The reader knows records by their content, but every new tool has its own habits: [benchmarks.md](benchmarks.md#the-same-incidents-in-other-formats). When much can't be read, or a suspect's output was never measured, the answer stays LOW unless a replay proves it.
- **The report's own table:** when a report writes a table and that table's measurements lie in the bundle, the Court may suspect the report's job instead of what fed it, at LOW. The reader for foreign formats avoids this by setting the report above its table. A folder written directly in Secant's format doesn't get that help.
- **Many tables:** an investigation may ask the copy 400 questions, plus 10 for each table. Measured with up to 404 models: [benchmarks.md](benchmarks.md#large-platforms).
- **Large tables:** when the copied days would hold more than 5 million rows of one table, fewer earlier days are copied, and the package says so.
- **One process.** No high availability. The state is one folder that can be backed up.
- **The audit chain** shows edited and removed lines, not lines cut off at the end by somebody who can write to the database file.
