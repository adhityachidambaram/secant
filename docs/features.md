# Feature inventory

What exists, where it lives and what checks it. Anything not listed here does not exist.

**Origin:** *kept* from the first version, *improved*, *rebuilt*, *replaced*, *new*. The reasons are in [02_transformation_plan.md](02_transformation_plan.md).

## Find

| Feature | Origin | Code | Checked by |
|---|---|---|---|
| Looks at every table and run of a business day without an alert | new | `ingest/scan.py` | `test_ingest` |
| Slow drift: small daily excesses add up (CUSUM) | new | `secant_court/trend.py` | `bench/detection.py` |
| False alarm needs evidence: the ledger agrees, or a recorded recovery and no failed job. Without a ledger every new change is tried on the copy first | improved | `secant_court/observe.py` | `test_observe_generic`, `test_no_ledger` |
| What changed after the last healthy run, when change and error share no word | new | `explain.py`, `concerns.py` | `test_since_healthy` |
| How far off is wrong is learned from healthy days | new | `secant_court/tolerance.py` | `test_ingest` |
| Severity from money gap, deadline and spread; alerts grouped by shared cause | improved | `secant_court/observe.py` | `test_secant_court` |

## Investigate

| Feature | Origin | Code | Checked by |
|---|---|---|---|
| Reads a real project: Git, DuckDB, run list, logs, ledger, telemetry | new | `ingest/` | `test_ingest` |
| Reads an incident in any format: JSON, CSV, YAML, logs, `git log`, notes, database files, zips. Says what it assumed and what it left out | new | `ingest/anything/` | `test_any_bundle`, `bench/foreign.py` |
| Reads Google Cloud's own exports: Cloud Logging, audit logs, BigQuery jobs, Composer tasks, Cloud Monitoring, Service Health | new | `ingest/anything/cloud.py` | `test_any_bundle`, `bench/scenarios/cloud.py` |
| A change that only gave a right is never linked to a refusal | new | `secant_court/words.py`, `playbooks/05*` | `test_any_bundle` |
| Every suspect has a readable name and one sentence for its status | new | `report/words.py`, `agent/court.py` | `test_approval_page` |
| Lists every change, failed job and shared dependency as a suspect | kept | `secant_court/census.py` | `test_secant_court` |
| Playbook per failure class, plus one for the unknown | improved | `playbooks/` | `test_playbooks` |
| Read-only proxy, tool lock, loop breaker, budgets | kept | `tools/`, `harness/` | `test_readonly`, `test_harness` |
| Telemetry as a second kind of evidence | new | `secant_court/telemetry.py`, `where.py` | `test_telemetry` |
| Failures, silence, error lines and requests that lose time: the order of services is learned from measured failures. Elsewhere a fixed rule decides | new | `secant_court/signs.py`, `signs.json`, `said.py`, `paths.py` | `test_telemetry`, `test_said`, `test_paths` |
| Faults that move no reading far: a service that asks more, writes more, never gives memory back, stands still again and again, or answers in a way its askers fail on. Found with an alert and without one | new | `secant_court/signs.py`, `paths.py`, `said.py`, `detect.py` | `test_quiet_faults` |
| A service is named alone only with enough belief and a plain sign of its own. Otherwise the two or three likeliest are named, with the check that tells them apart | new | `secant_court/signs.py`, `where.py`, `next_step.py` | `test_said` |
| Readings are held against the service's own healthy swings | new | `secant_court/telemetry.py` | `test_telemetry` |
| Lines that say a service was stopped, killed or started count for that service, also when systemd, Podman, Docker, Kubernetes, Pacemaker or HAProxy wrote them. Only the first 90 seconds count: a later restart is mostly the work of a health check | new | `secant_court/stops.py`, `said.py` | `test_stops` |
| The callers of a service are held against each other. Where one alone is refused or no longer gets through, the fault lies with it. Where nobody gets through, it lies with the service. With one caller only, both are named | new | `secant_court/paths.py`, `signs.py` | `tests/test_paths.py` |
| `used_by.json` may state which jobs use a part of the platform. An answer to Secant's question goes there, and the change is then weighed like any other | new | `secant_court/bundle.py`, `census.py` | `test_since_healthy` |

## Diagnose

| Feature | Origin | Code | Checked by |
|---|---|---|---|
| Undo and replay on a read-only copy | rebuilt | `undo.py`, `replay.py`, `sqlguard.py` | `test_repair_engine` |
| Possible worlds: guilty only when the repair needs it | new | `repair.py` | `test_repair_engine` |
| One edit taken out of a stack of edits | new | `edits.py` | up to 64 edits |
| Exact row repairs: duplicates, values never seen, slipped units | new | `mend.py`, `oddrows.py` | `test_repair_engine` |
| The copy must rebuild a healthy day first | improved | `drift.py` | tampered copy |
| Owner's metric contract | improved | `contract.py` | the team's worked example |
| Works without a ledger, and says how much less that proves | improved | `decide.py` | `test_no_ledger` |
| Chance that the answer is right; list of names when unsettled | replaced | `belief.py` | families it never saw |
| What to check next, most useful question first | new | `next_step.py` | `test_repair_engine` |
| Every sentence points at stored evidence | improved | `claims.py`, `claims/` | `test_citations` |

## Recommend and approve

| Feature | Origin | Code | Checked by |
|---|---|---|---|
| Remedy per cause: smallest patch, risk with reasons, way back. Level 2 only | rebuilt | `remedy.py` | replayed on the copy |
| Plan under a condition only the owner can confirm | new | `remedy.py` | `test_no_ledger` |
| Checks after the fix, written before it | new | `verify.py` | fixed, unfixed and over-fixed exports |
| Roles, one-time ticket, evidence opened first, exact plan | replaced | `service/review.py` | `test_service` |
| Audit log as a chain of keyed hashes | new | `service/security.py` | an edited line is found |

## Use

| Feature | Origin | Code | Checked by |
|---|---|---|---|
| Typed API with OpenAPI description | new | `service/app.py` | `test_service` |
| Console: Command Center, War Room, causal graph, evidence explorer, replay lab, remediation, approval console, benchmark lab, live run | new | `frontend/`, `web/` | `test_web`, `frontend/e2e/walk.ts` |
| The same page as one file, without a server | rebuilt | `report/` | `test_approval_page` |
| The look: a folded-paper shape for every page, glass panels, one balanced palette in dark and light, checked for contrast | new | `frontend/src/lib/lowpoly.ts`, `frontend/src/components/scene/`, `frontend/src/styles/tokens.css` | `frontend/src/lib/look.test.ts` |
| Five dashboards instead of one entry for each page: Command Center, Monitoring, Investigations, Fix and Approve, Proof and Admin. Their parts are tabs, and every page keeps its address | new | `frontend/src/app/nav.ts`, `frontend/src/app/dashboard-bar.tsx` | `nav.test.ts`, `test_pages` |
| Connections: every server and data project Secant reads from, added and changed in one place | new | `frontend/src/pages/connections.tsx` | `test_pages`, `frontend/e2e/walk.ts` |
| Command Center scene: the core, the connected servers and projects and the other four dashboards as islands, each with its real state. In 3D where the browser can, as a still picture elsewhere and for people who want less movement | new | `frontend/src/components/scene/universe-3d.tsx`, `frontend/src/lib/universe.ts` | `frontend/src/lib/scene.test.ts` |
| Universal Intake: files of any size up to 200 MB, one by one, told apart by their first bytes, with checksum, copies and advice, and a description in one's own words | new | `service/intake.py`, `frontend/src/pages/intake.tsx` | `test_intake` |
| Decomposition of every run: what became of each file, the moments with file and line, parts and links, readings out of range, what was assumed or is missing. Also for files that made no incident | new | `service/breakdown.py`, `frontend/src/components/breakdown/` | `test_breakdown`, `frontend/src/lib/breakdown.test.ts` |
| Signal Observatory: live readings of servers through a small collector, what is unusual about them noticed in four ways (limit, usual range, steady growth, silence), and one button from a signal to an investigation. A signal never claims a cause | new | `collector/secant_collector.py`, `service/watching.py`, `service/readings.py`, `service/assets.py`, `frontend/src/pages/signals.tsx` | `test_signals`, `frontend/src/lib/signals.test.ts` |
| Infrastructure Map: the watched servers in 3D, or as a still picture and a list, with their real state, who needs whom, what a fault can reach, filters, and a look back over one day from the signals that were kept | new | `frontend/src/lib/map.ts`, `frontend/src/components/map/`, `frontend/src/pages/map.tsx` | `frontend/src/lib/map.test.ts`, `frontend/src/lib/scene.test.ts` |
| Six made-up servers in the demonstration, marked as such, with a button to break one | new | `demo/servers.py`, `frontend/src/components/signals/sample-servers.tsx` | `test_demo_web` |
| The audit log can be searched by words, person, kind and day, and the search is in the page's address | new | `service/security.py`, `frontend/src/pages/audit.tsx` | `test_audit_search` |
| The causal graph at every moment the evidence gives a time for: what had run, what was written, how far the damage had come | new | `frontend/src/lib/graph-time.ts` | `graph-time.test.ts` |
| At most 50 investigations wait at a time; more are refused and told so | new | `service/runs.py` | `test_load` |
| Incident desk: a number such as INC-2026-000001, an owner, hand-overs, comments, links between incidents, and a note to the owner when something happens. None of it is evidence or touches the answer | new | `service/desk.py`, `frontend/src/components/warroom/desk.tsx` | `test_desk`, `frontend/src/lib/desk.test.ts` |
| Asking again with less evidence: the same engine on copies, each time with one source left out, and once as if the named change had never been written down. Shows what an answer stands on and whether it comes out again | new | `service/without.py`, `frontend/src/components/replay/less-known.tsx` | `test_without`, `frontend/src/lib/labs.test.ts` |
| Benchmark Lab, compare: two versions of the engine on the same incidents, with or without a ledger; the engine beside language models; false alarms, faults seen and speed. Read from the files in `docs/results/` | new | `service/measured.py`, `frontend/src/components/benchmarks/more.tsx` | `test_without`, `frontend/src/lib/labs.test.ts` |
| Search over playbooks and decided incidents (BM25) | new | `service/knowledge.py` | `test_service` |
| Live demo: a company you can break | new | `demo/` | `test_ingest`; the live part by hand |
| Command line for one bundle or a folder of them | kept | `agent/` | `test_full_evidence` |

## Protect

| Feature | Origin | Code | Checked by |
|---|---|---|---|
| Secrets and personal data masked before any model or export | improved | `guardrails/redactor.py` | `test_redaction` |
| Planted instructions found in any disguise and withheld | improved | `guardrails/injection_guard.py` | `test_injection`, red team |
| Planner sees handles only; reader has no tools | rebuilt | `dual_llm/` | `test_agent_safety` |
| A stage that fails lowers confidence | rebuilt | `agent/court.py` | `test_agent_safety` |

## Removed

- `p2/`, two spare sets of playbooks and prompts, four benchmark scripts, the old report template. Where each went: [ledger](transformation_ledger.md#removed-or-moved).

## Left out on purpose

- **A button that applies the fix.** The brief and the project's own rules forbid it.
- **A chat box.** Every answer already has its evidence beside it.
- **A vector database.** Two sentence models were tried for matching changes to errors: 59% and 67% right, where a guess gives 25%. Not good enough to act on.
- **A message queue and many cooperating agents.** Neither makes a diagnosis more correct.
