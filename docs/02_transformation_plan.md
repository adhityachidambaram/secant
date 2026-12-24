# Transformation Plan

Made after the audit and before any code change. Status of each line is kept in [the ledger](transformation_ledger.md), not here.

## 1. Project Transformation Matrix

Priority: **P0** fixes something that can mislead a person. **P1** is a clear gain. **P2** is useful if time allows.

| Research discovery | Existing implementation | Required transformation | Expected benefit | Priority | Validation |
|---|---|---|---|:--:|---|
| Actual causes are *minimal* sets (Halpern and Pearl; Zeller and Hildebrandt, 2002) | "Undo moved the total by 1%" is enough to convict | **Repair sets:** convict only the smallest set of undos that restores the ledger; clear a mover the ledger already includes | Innocent changes are no longer blamed (D1) | P0 | New `innocent_mover` incidents, before and after |
| Delta debugging finds the guilty edit in few tests (Zeller and Hildebrandt, 2002) | Only the last edit of a stacked SQL file can be tested | **Bisect** across stacked edits to one query | Names the edit, not just the file | P1 | Chains of 4 to 64 edits, count of replays |
| Replay is valid only for repeatable work (project spec S4) | A regex decides what may run; `now()` is replayed with today's clock | **Eligibility check** from DuckDB's own parser; **frozen clock**; non-repeatable work can never support HIGH | No false proof from a query that would not repeat | P0 | Clock, random, incremental and multi-statement SQL cases |
| Agents fail by not closing the investigation (Kim et al., 2602.09937) | Closure gate exists twice, one copy inert; a Court crash fails open | One gate, **fail closed** | A broken tool lowers confidence, never raises it | P0 | Failure injection on every stage |
| Confidence must match hit rate (Zadrozny and Elkan, 2002; Guo et al., 2017) | Map fitted on 251 easy incidents | Refit on easy, reworded and hostile incidents, split by scenario family | A stated 60% means 60% | P1 | Brier score and calibration error on families never used to fit |
| Conformal sets give a coverage promise (Angelopoulos and Bates, 2107.07511) | One name, even when unsure | **Suspect set** that holds the true cause at a chosen rate | The reader knows how many names to check | P1 | Measured coverage and set size |
| Dose must fit response (Bradford Hill) | First abnormal table, ties alphabetical | Compare the **size** of each abnormality with the size of the gap | Fixes the one settled-but-wrong case (D12) | P0 | `silent_parser` incidents and new silent-loss cases |
| Meaning, not wording (Sentence-BERT, 1908.10084) | First-five-letters matching | Optional local sentence model proposes links; the Court still decides | Recovers reworded incidents (D10) | P1 | A **new** reworded set written by an independent model |
| Small drifts hide under daily thresholds (Page, 1954) | No detector | Seasonal robust score, completeness checks and **CUSUM** | Finds a 0.2% per day leak that no daily check sees | P1 | Injected anomalies against 3-sigma and Isolation Forest |
| Generic change-point ranking is a strong baseline (BARO, 2405.09330; RCAEval, 2412.17015) | No telemetry-only mode | Second evidence mode for service metrics, never above MEDIUM; RCAEval reader | Works when nothing can be replayed | P1 | Simulator now; RCAEval when the download is approved |
| Data and control flow stay apart (CaMeL, 2503.18813) | Planner prompt carries raw names (D8) | Planner sees opaque handles only | A planted name cannot reach a planning prompt | P0 | Planted instructions in every field, prompts captured |
| Humans rubber-stamp (project spec S5) | Typed name, hash over part of the package | Sign-in, roles, one-time code, evidence opened first, hash over everything shown | An approval means something | P0 | Replay, stale, wrong-role and unopened-evidence tests |
| Judges test with their own data | Command line and static pages | API, database, live console | It can be used, not just read | P0 | Browser and API end-to-end runs |

## 2. Feature decisions

| Feature | Decision | Why |
|---|---|---|
| Court tests T1 to T7, ledger, placebo, fidelity | RETAIN | Measured strength |
| Playbooks, tool lock, read-only proxy, trace chain | RETAIN | Working and tested |
| Generators and red team | RETAIN, extend | Needed for honest measurement |
| Observe, severity, grouping | IMPROVE | Computed from data, not copied from the alert |
| Redaction | IMPROVE | One redactor, one placeholder style |
| Confidence and calibration | IMPROVE | Refit on harder incidents |
| Court internals | REBUILD | Safe for parallel runs, small modules, same public names |
| Deciding rule | REBUILD | Repair sets |
| Approval | REBUILD | Real identity, one-time code |
| Static page as main interface | REPLACE | API plus console; the static page stays as an export |
| Regex SQL guard | REPLACE | Parser-based guard |
| `p2/` | REMOVE | Its replay and share split already exist in the Court; its one unique idea, a metric contract, moves into the Court |
| Unused prompts, unused schemas | REMOVE | Dead code |
| Detection, drift | ADD | Duty 1 of the brief |
| Telemetry-only mode, RCAEval reader | ADD | First outside test |
| API, database, console | ADD | A usable product |
| Post-fix verification | ADD | Closes the loop without touching production |

Left out on purpose: a chat box, an auto-fix button, a vector database, a message queue and multi-agent role play. None of them makes a diagnosis more correct.

## 3. New features, seven questions each

**Repair sets**
1. *Problem:* innocent changes were blamed. 2. *Why it matters:* a wrong rollback adds a second outage. 3. *Research:* minimality in actual causation; delta debugging. 4. *Different:* the ledger decides which moves were legitimate. 5. *How:* `secant_court/repair.py`, exhaustive up to 4 changes, delta debugging above that. 6. *Tested:* `innocent_mover` incidents. 7. *Requirement:* diagnose the cause, not a symptom.

**Stacked-edit bisect**
1. Ten edits to one query in a week. 2. "The query changed" is not an answer. 3. Delta debugging. 4. It bisects on money, not on a pass/fail test. 5. `secant_court/bisect.py`. 6. Chains up to 64 edits. 7. Trace the fault to its origin.

**Replay eligibility and frozen clock**
1. Some work cannot be repeated. 2. A replay that would not repeat is false proof. 3. Spec S4. 4. Uses the database's own parser and pins time functions to the incident. 5. `secant_court/eligibility.py`. 6. Clock, random, incremental, multi-statement cases. 7. Honest uncertainty; read-only.

**Detection**
1. Nothing was watching. 2. Silent errors never raise an alert. 3. Page 1954; Deequ. 4. One score per table and day with a reason in words. 5. `detect/`. 6. Injected anomalies, healthy streams for false alarms. 7. Observe and detect.

**Telemetry-only mode**
1. No ledger and no SQL in many systems. 2. The method should say how much weaker it is there. 3. BARO, RCAEval. 4. It is capped below HIGH, because nothing is undone. 5. `telemetry_rca/`. 6. Simulator, then RCAEval. 7. Works outside the nine classes.

**API, database, approvals, console**
1. Files are not a product. 2. Judges and engineers need to use it. 3. Spec S5. 4. The approval needs the evidence to be opened. 5. `service/`, `web/`. 6. API, security and browser tests. 7. Human approval, live demo.

**Post-fix verification**
1. "Did the fix work?" was left open. 2. It is the last step of every incident. 3. Placebo logic, applied after the fix. 4. Read-only: it checks a new export. 5. `secant_court/verify.py`. 6. Fixed, half-fixed and unfixed exports. 7. Recommend validation steps.

## 4. Target architecture

```mermaid
flowchart TB
  subgraph Console
    W[web/: inbox, case, approval, audit, results]
  end
  subgraph Service["service/ (FastAPI, SQLite)"]
    A[auth and roles] --- API[typed API] --- R[run queue, live events]
    API --- DB[(cases, runs, decisions, audit chain)]
  end
  subgraph Agent["agent/ (read-only pipeline)"]
    O[observe] --> I[investigate] --> C{evidence type}
    C -->|SQL + ledger| COURT[secant_court: replay and convict]
    C -->|service metrics| TEL[telemetry_rca: rank, capped]
    COURT --> P[package, null remedy in Level 1]
    TEL --> P
  end
  D[detect/] --> O
  M["dual_llm/ (optional, proposes only)"] -.-> COURT
  T["tools/ read-only connectors"] --> I
  W <--> API
  R --> O
  P --> DB
```

**Why each change is needed**
- *Per-run context instead of globals:* a server runs incidents in parallel.
- *Two evidence modes:* undo-replay proves; metrics only suggest. The reader must see which one was used.
- *Database:* approvals and audit need integrity rules that files cannot give.
- *Console over API:* every number on screen can be traced to one endpoint and one evidence id.

## 5. Migration

| Component | From | To | Safety check |
|---|---|---|---|
| Court | `court.py` | `court.py` (public names) + small modules | Same 326 incidents, compared field by field before any behaviour changes |
| P2 | `p2/` | metric contract inside the Court | Its worked example becomes a Court test |
| Approval | `agent/review.py` | `service/` | Old command line still works |
| Page | `report/` | `web/`, page kept as export | Existing page tests |
| Outputs | files | files + database | Same JSON schema |

## 6. Order of work

1. Core safety: encodings, one redactor, fail closed, opaque handles, full plan hash, parallel-safe context.
2. Engine: eligibility, repair sets, bisect, dose check, cheaper planning.
3. Data: detection, telemetry mode, new incident families, model baselines, calibration.
4. Product: API, database, approvals, console.
5. Proof: full tests, failure injection, before and after on the same incidents.
6. Documents: design, API, database, demo, judge questions.

## 7. How it turned out

The plan above is left as it was written. What was built differs in names and in a few decisions:

| Planned | Built |
|---|---|
| `eligibility.py`: which query may be replayed | `secant_court/sqlguard.py` and `replay.py` |
| `bisect.py`: search a stack of edits | `secant_court/edits.py` and `undo.py` |
| `detect/`: find incidents without an alert | `ingest/scan.py`, `secant_court/trend.py`, `health.py` |
| `telemetry_rca/`: a second engine for metrics | One engine: `secant_court/telemetry.py` and `where.py`. Two engines would have disagreed |
| Repair sets chosen by "moves the total" | Possible worlds weighed against the ledger. The planned rule still blamed innocent changes |
| A calibration curve | A learned chance per answer, and a list of names for open ones |
| Everything needs a ledger | Works without one, says less, and prepares a plan under a condition |
| Incidents as prepared bundles | Also a real project: Git, warehouse, runs, logs, ledger |

What changed in the end, with tests: [transformation_ledger.md](transformation_ledger.md).
