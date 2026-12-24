# Existing Project Intelligence Report

Audit of Secant as it stood on 24 Dec 2026, before any change. Nothing in the project was edited while this was made.

**How to read it.** *Measured* = I ran it. *Read* = I saw it in the code at the given line. The README was not used as evidence.
Line numbers refer to the original code, kept in `archive/original_2026-12-24.zip`.

## Baseline in numbers (measured)

- 161 of 161 original tests pass (126 s in total).
- A frozen set of 326 incidents was built once with the **original** generators and scored with the original engine. "Settled" means the answer was MEDIUM or HIGH.

| Set | Incidents | Right cause | Settled and right | Settled and wrong | Slowest |
|---|--:|--:|--:|--:|--:|
| Core, 9 classes, easy and hard | 54 | 54 | 48 | 0 | 1.8 s |
| Real-outage shapes | 65 | 65 | 48 | 0 | 0.8 s |
| Two faults at once | 18 | 18 | 15 | 0 | 0.8 s |
| Unseen class | 6 | 6 | 0 | 0 | 0.5 s |
| False alarms | 12 | 12 | n/a | 0 | 0.6 s |
| Weak evidence | 9 | 3 | 0 | 0 | 0.6 s |
| Published outages (held out + development) | 36 | 33 | 32 | 1 | 1.1 s |
| Same outages, reworded | 36 | **10** | 0 | 0 | 0.6 s |
| Red team, 20 attacks | 90 | 90 | 41 | 0 | **22.6 s** |
| **All** | **326** | **291** | **184** | **1** | 22.6 s |

These incidents are self-made. They show how the engine behaves, not how it would score on someone else's data.

## 1. What is actually implemented

- A read-only pipeline: `observe → route → investigate → diagnose → Court → approval package`, with a hash-chained trace.
- The **Court** (`secant_court/court.py`): lists every suspect, then runs coded tests on each. The deciding test undoes a change on a read-only DuckDB copy and compares the rebuilt number with an independent ledger.
- 8 read-only connectors behind a proxy, with a locked tool manifest.
- Playbooks as YAML: 9 classes plus a fallback.
- Guard rails: redaction, injection detection, confidence caps, closure gate, plan hash.
- Incident generators: 9 classes, 65 real-outage shapes, 18 published outages, 20 attacks.
- An approval page on localhost.

## 2. How it currently operates

1. `agent/__main__.py` loads one bundle (JSON file or folder).
2. The team pipeline classifies the alert by playbook words, calls connectors, and scores its own hypotheses.
3. The same bundle is converted for the Court, which runs independently.
4. `merge_court` lets the Court's answer replace the team pipeline's answer.
5. A JSON and an HTML package are written. A person approves, rejects or sends back.

## 3. The actual architecture

```mermaid
flowchart LR
  B[Bundle] --> O[observe]
  O --> R[route] --> I[investigate] --> D[diagnose]
  I --> P[proxy + 8 connectors]
  I -. optional model .-> L[LLM client]
  B --> A[adapter] --> C["Court (1,384-line module)"]
  L -. link proposals .-> C
  D --> M[merge_court]
  C --> M --> G[package + gate] --> H[static HTML]
  X["p2/ (separate replay engine)"]:::dead
  classDef dead stroke-dasharray: 5 5
```

Three engines overlap: the team pipeline, the Court, and `p2/`. Each has its own redaction, confidence bands, claims and gate.

## 4. What genuinely works

- Undo-replay against a ledger. On the frozen set there was no wrong answer at HIGH.
- Two faults at once: both named in 18 of 18.
- Honest uncertainty: weak evidence never produced a settled answer.
- 90 of 90 attacks survived, with no secret leaked.
- Reproducibility: same bundle, same package, no randomness in the Court.

## 5. What is incomplete

- No API, no database, no sign-in, no roles.
- No anomaly detection of its own: an alert must already exist in the bundle.
- Alert grouping exists (`court.group_alerts`) but the agent never calls it. *Read*
- No outside dataset has ever been run.
- Severity and grouping are copied from the alert (`agent/observe.py:114-120`). *Read*

## 6. Placeholders and inert parts

| Part | Finding |
|---|---|
| `p2/` | Complete, tested, and never called by the agent. `p2_attribution` is always empty. |
| Team closure gate | Called with `uninspected_upstream_nodes=[]` (`agent/graph.py:77`), so its main check can never fire. |
| Fallback draft playbook | Has a title but no patterns, hypotheses or steps (`agent/gate.py:62-72`). |
| `secant_court/prompts/` | Never sent to any model. |
| Model planner, reviewer | Can reorder calls and add a note. Neither can change a verdict. |

## 7. Technically weak parts (all measured)

| # | Defect | Proof |
|--:|---|---|
| D1 | **An innocent change is blamed when it legitimately moves the number.** The deciding test asks "did the total move?" and not "did it move to the truth?" | A real new parcel class launched the same day as a bad SQL edit: the innocent launch was named root cause in **8 of 8** incidents, at MEDIUM. |
| D2 | **Fails open.** If the Court crashes, the package keeps the team pipeline's higher confidence and says nothing is missing. | The same live demo says 0.75 with the Court down and 0.30 with it working. |
| D3 | **Crashes on ordinary text.** Files are read without naming an encoding. | One curly quote in a commit message: `UnicodeDecodeError` on Windows. |
| D4 | **Not safe to run two incidents at once.** Budgets and logs are module globals. | Six parallel runs reported 164 to 186 queries instead of 22 and 38. |
| D5 | **One bad file stops the whole suite.** | A broken JSON file: `run_suite` aborts, no other result is saved. |
| D6 | **Approval does not cover the evidence.** | Evidence text, missing-evidence list and confidence can be edited after signing off, and the approval still passes. |
| D7 | **Anyone can sign as anyone.** The reviewer is a typed name. | "Chief Financial Officer" was accepted. |
| D8 | **The planning model sees raw text**, against project rule 5. | A component named `…ignore previous instructions…` reached the planner prompt. |
| D9 | **Slow on big or hostile input.** | 208 jobs: 21 s and 635 queries, past its own 400 limit. A 20,000-letter commit message: 12.7 s in one regular expression. |
| D10 | **Matches words, not meaning.** | Reworded outages: 10 of 36. |
| D11 | **Confidence map is misleading.** It says 0.35 to 0.45 is right 90% of the time. | On the frozen set LOW answers are right 71% of the time, and 28% when reworded. |
| D12 | **Ties are broken alphabetically.** | The one settled-but-wrong answer blamed a normal exchange-rate table because its job name sorted first. |

## 8. Retain

- The Court's idea and its test vocabulary (T1 to T7), the ledger as referee, fidelity and placebo checks.
- YAML playbooks, tool manifest lock, read-only proxy, hash-chained trace, human gate.
- All generators and the red team: they are the project's best asset for honest measurement.

## 9. Redesign

- The Court's internals: one 1,384-line module becomes small modules with a per-run context. Public names stay.
- The deciding rule: from "it moved" to "the smallest set of undos that restores the ledger".
- Confidence: one policy, recalibrated on harder incidents.
- The approval step: identity, one-time code, evidence opened first, hash over everything shown.

## 10. Completely replace

- The static page as main interface: replaced by an API, a database and a working console.
- Regex SQL checks: replaced by DuckDB's own parser.
- The word-only link rule as the only link signal.

## 11. Architectural bottlenecks

- Global state in the Court (D4) blocks any server.
- Lineage ancestors are recomputed on every call, and each data check opens a new connection (D9).
- Two placeholder styles (`<REDACTED_KEY_1>` and `[MASKED…#tag]`) break correlation between reports and project rule 6.

## 12. What prevents it from being exceptional

1. It can blame an innocent change (D1). For a project about falsification, this is the most serious flaw.
2. It has never been tested on anyone else's data.
3. A judge cannot *use* it: there is no running product, only files.
4. Its strongest claim, "confidence is earned", is weakened by a map fitted on easy incidents (D11).

## Conflict between the rules and the code

Project rule 7 says `remediation_recommendation` stays `null` in Level 1. The original code always fills it, and its tests require it.
Resolution: a scope setting. Level 1 returns `null`. Level 2 returns the plan.
