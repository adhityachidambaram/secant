# Secant: design document

Team Goofygenhacks. IITM FedEx SMART Center Hackathon, Shaastra 2027.

## 1. The problem and the answer

One number on a data platform is wrong. Jobs are green, ten things changed, and the loudest error is three steps away from the fault. Secant says what broke, where, why and what to change, and then waits for a person.

**The deciding idea:** a suspect is convicted only if the number comes back when it is taken out. Secant builds the report again on a read-only copy, without the change, and compares it with an independent ledger. A language model may name suspects. It can't convict one.

| Duty in the brief | How |
|---|---|
| Observe and detect | Every table and run of a day is held against its own past, the report against the ledger. A false alarm needs evidence too |
| Investigate | Every change, failed job and shared dependency is a suspect. Each faces the same tests |
| Diagnose | The smallest repair that restores the ledger. Symptoms are kept apart from causes. What is missing is named |
| Recommend | Level 2: smallest patch, risk with reasons, way back, checks. Always `PROPOSED_NOT_APPLIED` |
| Approval package | JSON and a page. One-screen answer first, evidence behind every sentence |

**Any incident, in any format.** A bundle may be JSON, CSV, YAML, plain logs, `git log`, notes, a database file, or Google Cloud's own exports (Cloud Logging and audit logs, BigQuery jobs, Composer task instances, Cloud Monitoring, Service Health). Records are recognised by what they hold. The package lists what was understood, assumed and not used; a field that looks like the answer is never read. No ledger, warehouse or metrics are required: what is missing is named, and lowers the confidence.

```mermaid
flowchart LR
  P["Platform<br/>Git, warehouse, runs,<br/>logs, ledger"] -->|read| I[ingest] --> E[["evidence folder"]] --> A[agent] --> C["Court:<br/>test, undo, replay"]
  M["model, optional"] -.->|suspects only| C
  C --> G["approval package<br/>pending_human_approval"] --> S["service and console"] <--> H((person))
  H -->|carries out the plan| P
```

## 2. One incident, worked through

In our demo company two colleagues commit on the same evening. One simplifies a query and loses the discounts of some shipments. The other adds a price rise that finance agreed to. Next morning the revenue report is a third too low, and both changes lie on its path.

| The report for that day, built on the copy | Total | Against the ledger (17,253.13) |
|---|---|---|
| As it was published | 11,435.72 | a third is missing |
| Without the commit "Simplify discount handling in staging" | 17,253.44 | the same, apart from rounding |
| Without the commit "Peak season surcharge of 3 percent, agreed with finance" | 11,102.61 | further away |

The first commit is the cause, HIGH. The price rise is cleared: it moves the number too, but the ledger already contains it. A check of times, words or lineage alone can't tell the two apart. Our first version blamed the price rise in cases like this.

## 3. How a cause is found

1. **Suspects.** All recorded changes, failed runs and shared regions, APIs and accounts.
2. **Cheap tests.** Before the alert? On the path to the report? Is its output unusual? Do others that share it fail? Did it get bad input? A failed test clears the suspect.
3. **Undo.** A recorded query is replaced by its earlier version. One edit in a stack is taken out alone, found by halving the stack. Damaged rows without a recorded change (duplicates, slipped units, values never seen) are repaired on the copy.
4. **Possible worlds.** Every combination that moves the number predicts a total. The ledger says how believable each prediction is, given the ledger's own noise on healthy days. Fewer faults are preferred.
5. **Verdict.** A suspect that nearly all belief needs (0.9) is a cause. One that nearly none needs (0.05) is cleared. Otherwise: not settled, with the check that would settle it.

**When nothing can be replayed,** the changes made since the last healthy run come first, and those about the part that failed before the others. That is a lead, always LOW.

This is why a legitimate price rise on the same day isn't blamed: undoing it moves the number, but away from the ledger.

**Guards against a false result**
- The copy must first rebuild a healthy day to what was published then.
- `now()` is set to the time of the incident; what can't be repeated is reported as not tested.
- A stored query runs only if DuckDB's own parser says it does nothing but read.
- An estimate is never labelled as verified.

**Confidence.** LOW, MEDIUM, HIGH come from which tests passed, with caps: a missing source caps at 0.45, no ledger at 0.7, an open rival at 0.7. A suspect that couldn't be tested lowers the confidence only while part of the gap is unexplained: if the copy meets the ledger with that suspect still in place, it didn't move the number. Beside the band stands a learned chance, fitted on built incidents and checked on failure families it never saw. It informs and never decides.

**Playbooks.** One YAML file per failure class routes the alert and tells the tests what belongs to that class. An unknown failure uses the fallback and gets a drafted playbook. Adding a class needs no code: [adding_a_failure_class.md](adding_a_failure_class.md).

**The nine classes of the brief**

| Class | An example from our incidents | What decides |
|---|---|---|
| 1 Data pipeline failure | A worker is killed after its memory was cut | The change names what the error names; new error; siblings |
| 2 Schema or contract change | A column is renamed at the source | First step whose output is off; the undo |
| 3 SQL or transformation error | A join multiplies rows | Undo on the copy |
| 4 Google Cloud service | A region fails, announced or not | Every job in that region fails, others don't |
| 5 Access and permissions | A role is taken from a service account | The change took what the error asks for. A role that was only given is no suspect |
| 6 Infrastructure or configuration | A time limit is lowered | The change names what the error names; earlier healthy runs |
| 7 API, quota, dependency | Too many queries at once | Jobs that share the API; new error |
| 8 Data quality at the source | Duplicates, a slipped unit, values never seen | Repair of the rows on the copy |
| 9 Framework or application code | A pinned package breaks an import | New error; the change names it |

## 4. What the agent does, and what it writes down

1. **Observe.** Is it real? Severity from the money gap, the deadline and what is built from it. Alerts with one cause are grouped.
2. **Route.** The playbook of the failure class says which questions to ask and which tools to use.
3. **Investigate.** Eight read-only tools, at most 40 calls. If an answer opens a new question, the agent goes back, at most twice, and every loop is recorded.
4. **Hand over.** The Court tests every suspect. The agent can't raise the Court's confidence.
5. **Package.** Everything stops at `pending_human_approval`.

| File | Holds |
|---|---|
| `approval_package.json`, `.html` | The answer, every suspect with a readable reason, what is missing, how a foreign file was read |
| `evidence_store.json` | Each piece of evidence with its hash |
| `reasoning_trace.json` | Tools called, evidence returned, hypotheses opened and closed, loops. Hash-chained; `python -m harness.replay` reads it back |
| `usage.json` | Time, calls, tokens, model if any |

## 5. Safety

| Risk | Control |
|---|---|
| Changing the platform | The database opens the warehouse in read-only mode, so a write fails there. DuckDB's parser lets only one `SELECT` through. Read-only mounts in Docker. No route or button applies anything. On top: tools limited to `get`, `list`, `fetch`, `read`, `search`. A test compares the project folder byte by byte before and after |
| Orders hidden in data | The planner sees opaque handles; the reader has no tools; suspicious text is withheld and listed |
| Made-up facts | Sentences are templates filled from stored evidence. No evidence, `UNVERIFIED` |
| Secrets and personal data | Masked before any model call, page or file. The same value gets the same placeholder |
| Rubber-stamping | Signed-in approver, one-time ticket, evidence opened first, exact plan hash. An admin can't approve |
| Rewriting history | Packages and decisions can't be changed; audit lines are sealed one to the next |
| A broken part | The answer drops to LOW and says what wasn't tested |
| Changed tools | Descriptions are pinned by hash; a mismatch stops the start |
| Running away | 15 minutes, 40 tool calls, 2 loop-backs, repeated calls refused |

**Reproducible.** The engine uses no randomness. Every package carries the hash of the code and settings that made it. The trace is hash-chained and can be read back without a model.

## 6. Results and limits

New incidents, first version and present one on the same folders. All incidents are built by us; there is no outside result yet.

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

Full tables, intervals and method: [benchmarks.md](benchmarks.md).

**Limits**
- Replay needs a DuckDB copy. Without one, or without a ledger, answers stay below HIGH.
- A fault that lay dormant until something else set it off, and two suspicious edits to one job on one day, often stay unsettled.
- Our own incidents flatter us. Real platforms will be harder.
- A format nobody prepared for costs answers: at its first look at one, the reader got 5 of 148 incidents right. It was corrected since. An answer now stays LOW when much of a bundle can't be read, or when a suspect's output was never measured.
- One service process per data folder; no high availability.

**Usage.** No language model is needed. In the published run none was called: [usage_declaration.md](usage_declaration.md). Software used and its licences: [THIRD_PARTY.md](../THIRD_PARTY.md). Sources of the methods: [research.md](research.md).
