# Where Secant stands against the master brief (Phase 1 map)

Written 28 December 2026 on branch round3 (newest zip secant-round5.zip, commit 35c16ef on team main eca814e). One line of the brief per row.
- **Done:** the work exists and a file shows it.
- **Partly:** some of it exists; what is missing is named.
- **Not started:** nothing yet.
Every figure here is from my own runs or the separate examiner's reports (secant-audit/); none is from an outside AI.

## In short
- **Strong:** the failure lab (Phase 2), the improve-and-check loop (Phase 8), outside reviews (Phase 7), the approval register (Phase 13).
- **Half way:** the audit itself (Phase 1), poor data (Phase 4), datasets (Phase 5), training (Phase 6), speed (Phase 9), security (Phase 10), the scorecard (Phase 11).
- **Not started:** the brief's folder layout and a CHANGELOG (Phase 12); a test of other kinds of model, such as Bayesian networks or graph networks (Phase 3).

## Phase 1: repository forensics
| Brief asks | Status | Proof, or what is missing |
|---|---|---|
| Read every part of the code | Partly | docs/module_map.md, docs/architecture.md, docs/01_project_intelligence_report.md. Size today: secant_court 45 files, ingest 24, agent 14, bench 19, service 12, frontend 115 (web pages and scripts), tests 48 |
| What works, what only seems to | Partly | The examiner's reports 1 to 8 (secant-audit/) test it from outside. Report 8: 55 of 100, main 53 |
| Architecture map, dependency graph, data flow | Partly | docs/architecture.md and docs/module_map.md hold the flow in words. No drawn graph of which module calls which |
| Failure propagation map | Not started | |
| Algorithm inventory | Partly | SECANT_RESEARCH/architecture.md and the tests T1 to T10 in secant_court/trial.py. Not one list |
| Technical debt list | Partly | SECANT_RESEARCH/breaking_kit/TRAPS.md and the review findings in secant-reviews/. Not one list |
| Security assessment | Partly | guardrails/ (injection, redaction, citations), tests/test_injection.py, tests/test_readonly.py; report 8: planted orders followed in 0 of 30 |
| Reliability assessment | Partly | Report 8: no crash on 24 attacks; one crash found (an unfinished ledger), fixed in round 5 |

## Phase 2: adversarial failure lab
| Brief asks | Status | Proof, or what is missing |
|---|---|---|
| A test set built to break Secant | Done | SECANT_RESEARCH/breaking_kit/ (make_cases.py and the makers make_h3 to make_h24), TRAPS.md |
| A: corrupt evidence | Partly | make_cases.py "damaged_" cases (wrong alert times, clock skew, missing readings, pods without traces); tests/test_any_bundle.py and tests/test_unfamiliar_evidence.py; report 6's crash cases. Missing: mixed time zones, encoding damage, out-of-order events as their own sets |
| B: distributed failures | Partly | Recorded kinds: slow, refusing, lock waits, crashes, memory leak, CPU burn, wrong key, retry storm, regional database timeouts, proxy pool, crash loop. Missing: DNS, network splits, replication lag, certificate expiry |
| C: causal ambiguity | Partly | Two faults at once, decoy changes, harmless changes beside guilty ones, cancelling faults (make_h24.py). Missing: feedback loops, circular calls |
| D: infrastructure and deploys | Partly | Deploy lists in every case (--deploys, --round3, --words, --values, --everyday), permission faults, memory and CPU. Missing: Kubernetes settings, disk full as recordings |
| E: unfamiliar and misleading | Partly | Drawn systems with new names (reconstructed_incidents/testbed/many.py), misleading alerts, "not enough evidence" cases. Missing: incidents of 5 to 20 mechanisms at once |
| Each test written down with truth, expected answer and rules | Done | expected.json in every case: story, cause, services, change, not_change, cant_tell |
| Fixed random seeds; every found failure kept as a regression test | Done | Seeds in ROUND*_PLAN.md; guard_all.py runs every group against round 3's zip and fails if any gets worse |

## Phase 3: rebuilding the reasoning
| Brief asks | Status | Proof, or what is missing |
|---|---|---|
| Is today's design able to solve unfamiliar incidents? | Partly | Report 8: 23 of 60 outages of newer kinds right (main 2) |
| Compare approaches: causal inference, Bayesian networks, graph networks, transformers and the rest | Not started | Only the learned order of signs against the hand rule and BARO was compared (SECANT_RESEARCH/model_evaluation_plan.md, reports/findings.md) |
| Hybrid against a single neural network | Not started here | Now in its own thread ("Neural network training for Secant", secant-training/) |
| Keep the reasoning apart from remediation and approval | Done | secant_court/ (reasoning), agent/remediator.py and agent/gate.py (remedy, approval) |

## Phase 4: very poor data
| Brief asks | Status | Proof, or what is missing |
|---|---|---|
| Curve at 100, 75, 50, 25, 10 percent | Partly | Examiner, report 8: 15, 13, 9 and 7 of 30 at 100, 50, 25 and 10 percent. My make_thin.py; two ideas for the low end tried on 28 Dec, neither kept (breaking_kit/ROUND3_RESULT.md) |
| Corrupted, contradictory, unfamiliar evidence | Partly | Report 8: damaged files 15 of 30; an extra readings file no longer changes the answer |
| Missing evidence is not proof | Done | "Nothing to compare with" when there is no ledger (round 5); "not enough evidence" on an alert and a map alone |
| Separate facts, strong and weak leads, unknowns, contradictions | Partly | Verdicts (ROOT_CAUSE, LIKELY_CAUSE, INSUFFICIENT_EVIDENCE), bands (HIGH, MEDIUM, LOW), claims marked VERIFIED. Report 7: a stated 90 percent or more is fully right in 77 percent, so the bands still claim too much |

## Phase 5: datasets
| Brief asks | Status | Proof, or what is missing |
|---|---|---|
| A registry with source and licence | Partly | SECANT_RESEARCH/dataset_inventory.csv (17 sources), dataset_provenance.json, download_manifest.csv. Licences not stated for every one |
| Split by incident, no leakage | Partly | RCAEval, OpenStack-RCA-Bench and MSDS split by name or time (model_evaluation_plan.md). No written leakage check for the published outages |
| Train, validation, calibration and independent test sets | Partly | Learning, validation and test for the learned order; the examiner's hidden exam is the independent test |
| Public incident reports | Done for reading | master_incident_catalog.csv (303 incidents); a daily research routine adds candidates |

## Phase 6: generalization and training
| Brief asks | Status | Proof, or what is missing |
|---|---|---|
| Hold out whole failure families, systems, sources and formats | Partly | Kinds and systems held out in turn for the learned order; 7 kinds never learned in its first test. Formats and sources not held out whole |
| A record for every training run | Partly | model_evaluation_plan.md, reports/trained_ranker_first_test.json |
| Never train on the final test | Done | Written rule in model_evaluation_plan.md; the examiner's cases are never seen |

## Phase 7: outside AI reviewers
| Brief asks | Status | Proof |
|---|---|---|
| ChatGPT and Gemini with set duties | Done | secant-reviews/ (by commit), the review desk task; the nightly public-code review |
| Builder answers every critical finding | Done | secant-reviews/2e70cb9/builder-answer.md, secant-reviews/e4dba7d/builder-answer.md |

## Phase 8: improve-and-check loop
| Brief asks | Status | Proof |
|---|---|---|
| Save, reproduce, fix, rerun, check nothing else fell | Done | Fresh recordings each round (round4 to round7), guard_all.py, breaking_kit/ROUND*_RESULT.md |
| Look for new kinds, not copies | Partly | New makers each round; the examiner adds new kinds each report |

## Phase 9: speed and size
| Brief asks | Status | Proof, or what is missing |
|---|---|---|
| Time per incident, memory, big files | Partly | Each answer records its seconds and whether it kept within budget; files over 50 MB are streamed (a 1.1 GB file was read). Missing: memory and CPU measured, many incidents at once |

## Phase 10: security
| Brief asks | Status | Proof, or what is missing |
|---|---|---|
| Planted instructions, oversized and broken files, archives | Done | guardrails/injection_guard.py, tests/test_injection.py; report 8: 24 attacks held |
| Analysis kept apart from running anything | Done | tests/test_readonly.py, agent/gate.py |
| Dependency scanning | Not started | Needs a scanner the project doesn't list yet; on the approval register before installing |

## Phase 11: scorecard
| Brief asks | Status | Proof, or what is missing |
|---|---|---|
| Many measures, not one number | Partly | The examiner's reports: grade by heading, sure and wrong, calibration error and Brier score (report 7), poor-data curve (report 6). No single scorecard file with all 15 measures |

## Phase 12: documents
| Brief asks | Status | Proof, or what is missing |
|---|---|---|
| /research/, /tests/ subfolders, /benchmarks/, /docs/ layout | Not started | What the brief asks for lives in SECANT_RESEARCH/ and docs/ today. This file is the first in research/ |
| CHANGELOG | Not started | Commit messages and ROUND*_RESULT.md stand in for it |

## Phases 13 and 14
| Brief asks | Status | Proof |
|---|---|---|
| Approval register | Done | secant-l2/WAITING_FOR_PRIYA.md |
| Checkpoints to resume from | Done | .task-notes/…/working-notes.md, one checkpoint per version |

## What I'd do next, in order
1. Report 8's remaining list: repairs whose titles don't say "fix", and the guilty deploy that is still held back.
2. The Phase 12 layout and a CHANGELOG, by linking what SECANT_RESEARCH already holds.
3. Licences and a leakage check for every dataset in the registry.
4. A drawn dependency graph and failure propagation map for Phase 1.
