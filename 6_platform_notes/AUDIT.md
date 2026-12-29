# Secant today, feature by feature

- Checked on 28 December 2026 against the team's main branch, commit eca814e.
- Read from the code. Each row names the file that shows it.
- 215 features of the brief: **104 work (A), 50 are partly there (B), 55 are missing (C), 6 need a better design (D).**
- Similar lines of the brief are one row, so the count depends a little on how they are grouped.

## The starting point, measured here

| Check | Result |
|---|---|
| Python tests (`python -m pytest -q`) | 806 passed, 0 failed |
| Console tests (`npm test`) | 9 passed, 0 failed |
| Type check (`tsc --noEmit`) | clean |
| Style check (`ruff check .`) | clean |
| Walk through every page in a browser (`npm run e2e`) | **not run**: no browser may be started on this computer |

## Per dashboard

| Part of the brief | A works | B partly | C missing | D redesign |
|---|---|---|---|---|
| 01 Command Center | 6 | 2 | 4 | 0 |
| 02 Infrastructure Universe | 6 | 3 | 5 | 0 |
| 03 Signal Observatory | 10 | 8 | 1 | 0 |
| 04 Universal Intake | 13 | 5 | 6 | 3 |
| 05 Problem Decomposition | 7 | 3 | 2 | 1 |
| 06 Incident Tracking | 6 | 2 | 5 | 2 |
| 07 War Room | 6 | 0 | 0 | 0 |
| 08 Causal Graph | 3 | 4 | 1 | 0 |
| 09 Replay Lab | 6 | 3 | 0 | 0 |
| 10 Remediation Studio | 3 | 2 | 0 | 0 |
| 11 Approval Chamber | 5 | 0 | 0 | 0 |
| 12 Integration Center | 1 | 3 | 8 | 0 |
| 13 Organisations and people | 3 | 2 | 6 | 0 |
| 14 Audit and Security | 8 | 2 | 3 | 0 |
| 15 Benchmark Lab | 4 | 5 | 1 | 0 |
| S6 Collection and live monitoring | 0 | 1 | 5 | 0 |
| S7 Detection methods | 5 | 2 | 2 | 0 |
| S8 Database | 3 | 0 | 4 | 0 |
| S9 and S10 API and scale | 5 | 2 | 1 | 0 |
| S4 Design system | 4 | 1 | 1 | 0 |
| **Total** | **104** | **50** | **55** | **6** |

## 01 Command Center

| Feature | | Where it is | Note |
|---|---|---|---|
| Total connected infrastructure | B | `frontend/src/components/command/platform.tsx` | Counts connected projects, not servers |
| Healthy, degraded and critical components | C | nowhere | No list of components outside an incident |
| Active abnormal signals | C | nowhere | Signals exist only inside a finished investigation |
| Open incidents | A | `frontend/src/components/command/status-strip.tsx` |  |
| Investigations in progress | A | `frontend/src/components/command/activity.tsx` | Live runs |
| Pending approvals | A | `frontend/src/pages/command-center.tsx` |  |
| Recently resolved incidents | A | `frontend/src/pages/command-center.tsx` | "Recently decided" |
| Investigation success statistics | A | `frontend/src/components/command/outcomes.tsx` | What became of each run |
| Monitoring activity | C | nowhere | Nothing is monitored continuously |
| Intelligence performance | A | `frontend/src/pages/benchmarks.tsx` | Shown in Benchmark Lab |
| Interactive 3D core | C | nowhere | Needs Three.js |
| Every card opens its module | B | `frontend/src/components/command/` | Most cards link; status numbers do not all |

## 02 Infrastructure Universe

| Feature | | Where it is | Note |
|---|---|---|---|
| Servers, VMs, containers, Kubernetes, cloud, brokers | C | nowhere | Secant knows jobs, tables and services of one incident |
| Pipelines, jobs, tables and their links | A | `service/picture.py, frontend/src/components/graph/` | Per incident |
| Add and connect infrastructure | B | `service/app.py (POST /api/projects)` | Only a secant.yaml data project |
| Remove connections safely | C | nowhere | A project can't be removed |
| Health status of a component | B | `service/picture.py` | For the day of an incident only |
| Live metrics | C | nowhere |  |
| Dependency relationships | A | `secant_court/bundle.py, secant_court/paths.py` |  |
| Zoom and rotate in 3D | C | nowhere | 2D graph zooms today |
| Filter by type | B | `frontend/src/pages/causal-graph.tsx` | Filters suspects, not component types |
| Failed and abnormal nodes marked | A | `frontend/src/components/graph/nodes.tsx` |  |
| Blast radius | A | `service/picture.py (hit), secant_court/package.py` |  |
| Historical infrastructure states | C | nowhere |  |
| Detail panel on click | A | `frontend/src/components/graph/inspector.tsx` |  |
| Demo data marked apart from live data | A | `frontend/src/app/top-bar.tsx` |  |

## 03 Signal Observatory

| Feature | | Where it is | Note |
|---|---|---|---|
| Host readings: CPU, memory, disk, network | B | `secant_court/telemetry.py, detect.py` | Read from files that are handed in, not live |
| Latency, HTTP errors, API response times | B | `secant_court/telemetry.py, paths.py` | From files |
| Database connections and pools | B | `secant_court/detect.json (connections, pool)` | From files |
| Queue backlogs | B | `ingest/anything/assemble.py` | From alert text and files |
| Application exceptions | B | `secant_court/said.py` | From logs in files |
| Process failures and container restarts | B | `secant_court/stops.py` | From logs in files |
| Pipeline failures | A | `ingest/scan.py` |  |
| Data-quality deviations | A | `secant_court/health.py, oddrows.py` |  |
| Live signal charts | C | nowhere | Chart shows days of one incident |
| Historical comparisons | A | `ingest/scan.py` | Each day against its own past |
| Dynamic thresholds | A | `secant_court/tolerance.py, detect.py` | Learned from healthy days |
| Anomaly detection | A | `ingest/scan.py, secant_court/detect.py` |  |
| Seasonal patterns | A | `secant_court/trend.py, health.py` | Weekday pattern only |
| Change-point detection | B | `secant_court/detect.py` | Finds when an incident began |
| Multivariate detection | B | `secant_court/signs.py` | Weighs many signs of one service together |
| Signal correlation | A | `secant_court/where.py, paths.py` | Within one incident |
| Missing-data detection | A | `secant_court/telemetry.py (silences)` |  |
| Alert severity | A | `secant_court/observe.py` |  |
| Signal becomes an incident | A | `service/runs.py` | For data projects |

## 04 Universal Intake

| Feature | | Where it is | Note |
|---|---|---|---|
| Logs, CSV, JSON, JSONL, YAML, SQL, text | A | `ingest/anything/sources.py` |  |
| ZIP, TAR, GZIP | A | `ingest/anything/sources.py` | Read in memory, nested up to 3 deep |
| Folders and many related files | A | `frontend/src/components/start/pickers.tsx` | Up to 200 files |
| Parquet, DuckDB, Avro | A | `ingest/anything/sources.py` |  |
| Configuration files | A | `ingest/anything/sources.py` |  |
| Git repositories | B | `ingest/anything, ingest/git_history.py` | A .git folder on disk works; browser upload drops deep paths |
| Monitoring exports (Prometheus, OpenTelemetry, Jaeger, Zipkin) | A | `ingest/anything/spans.py` |  |
| Google Cloud exports | A | `ingest/anything/cloud.py` |  |
| Server diagnostic bundles | B | `ingest/anything/` | Text parts are read; no special reader |
| Network traces (pcap) | C | nowhere | Binary files are marked unsupported |
| Screenshots | C | nowhere | Needs text recognition |
| PDFs | C | nowhere | Needs a PDF reader |
| Problem described in words | B | `ingest/anything/lines.py` | Works as a text file; no box to type in |
| Format-adapter design | D | `ingest/anything/sources.py` | Works, but new formats go into one 629-line file |
| Unsupported formats are explained | D | `ingest/anything/sources.py (manifest)` | The engine writes it down, and no page shows it |
| Large-file uploads | D | `service/handed_in.py` | 10 MB at most, sent as base64 text in one request |
| Streaming uploads | C | nowhere |  |
| Object storage | C | nowhere | Files stay on the service's disk |
| Archive inspection with limits | A | `ingest/anything/sources.py` |  |
| File integrity check | B | `ingest/anything/sources.py` | Checksums find copies; the sender can't compare them |
| Malware scan hook | C | nowhere |  |
| File-type check by content | A | `ingest/anything/sources.py (kind_of)` |  |
| Duplicate detection | A | `ingest/anything/sources.py` | Inside one bundle |
| Metadata extraction | B | `ingest/anything/sources.py (manifest)` | Kind, size and status; not shown |
| Timestamp normalisation | A | `ingest/anything/times.py` |  |
| Entity extraction | A | `ingest/anything/entities.py` |  |
| Links between files | A | `ingest/anything/assemble.py` |  |

## 05 Problem Decomposition

| Feature | | Where it is | Note |
|---|---|---|---|
| Identify every submitted file and its format | D | `ingest/anything/sources.py (manifest)` | Done by the engine, thrown away by the service |
| Extract, normalise, find times | A | `ingest/anything/` |  |
| Entities, services and dependencies | A | `ingest/anything/entities.py, graph.py` |  |
| Malformed or inconsistent records | B | `ingest/anything/sources.py` | Per file, not per record |
| Abnormal measurements | A | `secant_court/health.py, telemetry.py` |  |
| Event timeline | B | `frontend/src/components/warroom/timeline.tsx` | After the investigation only |
| Correlate evidence across files | A | `ingest/anything/assemble.py` |  |
| Competing hypotheses | A | `secant_court/census.py, trial.py` |  |
| Missing information | A | `secant_court/next_step.py` |  |
| Route evidence to analysis modules | A | `agent/router.py, playbooks/` |  |
| Evidence graph | B | `service/picture.py` | Pipeline graph with suspects; files are not in it |
| Visual decomposition workspace | C | nowhere |  |
| Trace each finding back to its file | C | nowhere | The engine's records don't keep file and line |

## 06 Incident Tracking

| Feature | | Where it is | Note |
|---|---|---|---|
| Unique incident number (INC-2026-000001) | D | `service/runs.py` | Id is project and day, so one incident a day per project |
| Severity, components, evidence, source | A | `service/shapes.py (Incident)` |  |
| First detected and last observed time | B | `service/migrations/001_start.sql` | Opened and updated, not last observed |
| Assigned investigator | C | nowhere |  |
| Status of investigation, cause, approval, fix check | A | `service/shapes.py (Status)` |  |
| Search, filter, sort | D | `frontend/src/pages/incidents.tsx` | In the browser, over the newest 200 only |
| Assignment | C | nowhere |  |
| Comments | C | nowhere |  |
| Add evidence to an open incident | C | nowhere | A new upload makes a new incident |
| Status transitions with rules | A | `service/review.py` |  |
| Notifications | C | nowhere |  |
| Historical comparisons | A | `service/knowledge.py` | Similar past incidents |
| Incident linking | B | `service/knowledge.py` | Similar ones are suggested, not linked by a person |
| Exportable reports | A | `service/app.py (report.html, report.json)` |  |
| History kept across versions | A | `service/migrations/001_start.sql` | Enforced by the database |

## 07 War Room

| Feature | | Where it is | Note |
|---|---|---|---|
| Summary, evidence, signals, hypotheses, progress | A | `frontend/src/pages/war-room.tsx` |  |
| Causal relationships and experiment results | A | `frontend/src/components/warroom/` |  |
| Confidence and open questions | A | `frontend/src/components/warroom/questions.tsx` |  |
| Root cause verdict | A | `frontend/src/components/warroom/verdict.tsx` |  |
| Live investigation timeline | A | `frontend/src/pages/live-run.tsx` |  |
| No model may invent evidence or confidence | A | `claims/, guardrails/citation_verifier.py` |  |

## 08 Causal Graph

| Feature | | Where it is | Note |
|---|---|---|---|
| Components, services, changes, evidence, causes | A | `frontend/src/lib/graph.ts` |  |
| Signals and events as nodes | B | `frontend/src/components/graph/` | State shown on nodes, not as nodes |
| Interactive exploration | A | `frontend/src/pages/causal-graph.tsx` |  |
| Filter relationships | B | `frontend/src/pages/causal-graph.tsx` | By suspects |
| Time slider | C | nowhere |  |
| Blast radius and dependency tracing | A | `frontend/src/lib/graph.ts (reach)` |  |
| Compare graphs over time | B | `frontend/src/components/graph/history.tsx` | History of a node |
| Observed and inferred links told apart | B | `ingest/anything/assemble.py` | Written in the notes, not drawn |

## 09 Replay Lab

| Feature | | Where it is | Note |
|---|---|---|---|
| Replay a past incident | A | `frontend/src/pages/replay-lab.tsx` |  |
| Alternative hypotheses | A | `secant_court/repair.py` |  |
| Change comparison | A | `frontend/src/components/replay/compare.tsx` |  |
| Counterfactual experiments | A | `secant_court/undo.py, replay.py` |  |
| Evidence left out on purpose | B | `tests/test_evidence_removal.py` | Tested in code, no page |
| Completeness levels | B | `bench/` | Measured offline |
| False-positive and robustness tests | B | `bench/detection.py` | Command line |
| Confidence calibration | A | `secant_court/belief.py` |  |
| Isolated, repeatable copies | A | `secant_court/sqlguard.py` | Read-only copy |

## 10 Remediation Studio

| Feature | | Where it is | Note |
|---|---|---|---|
| Issue, evidence, fix, components, risk, outcome | A | `secant_court/remedy.py` | Level 2 |
| Dependencies of a fix | B | `secant_court/remedy.py` | Condition only the owner can confirm |
| How to check and how to go back | A | `secant_court/verify.py, remedy.py` |  |
| Never repairs by itself | A | `service/app.py, tests/test_readonly.py` | No route applies a fix |
| Fixes for service and server failures | B | `playbooks/` | Advice only; can't be tried on a copy |

## 11 Approval Chamber

| Feature | | Where it is | Note |
|---|---|---|---|
| Evidence review before approving | A | `service/review.py` |  |
| Approve, reject, send back, with reason | A | `service/review.py` |  |
| Reviewer and decision history | A | `frontend/src/pages/approvals.tsx` |  |
| Decisions can't be changed | A | `service/migrations/001_start.sql` | Database triggers |
| Roles enforced on the server | A | `service/security.py` |  |

## 12 Integration Center

| Feature | | Where it is | Note |
|---|---|---|---|
| Data project (Git, DuckDB, run list, logs, ledger) | A | `ingest/project.py` |  |
| Linux and Windows servers | C | nowhere |  |
| Docker, Kubernetes | C | nowhere |  |
| PostgreSQL, MySQL, MongoDB, Redis | C | nowhere |  |
| AWS, Google Cloud, Azure | C | nowhere | Google Cloud exports are read as files |
| OpenTelemetry, Prometheus, Grafana | B | `ingest/anything/spans.py` | Files, no live connection |
| Kafka, RabbitMQ, API endpoints | C | nowhere |  |
| Connection setup and test | B | `ingest/project.py` | A wrong project file is refused with the reason |
| Credentials, kept secret | C | nowhere | No stored credentials today |
| Permission validation | C | nowhere |  |
| Health, last collection, frequency | B | `service/runs.py (_watch)` | One setting for all projects; not shown |
| Disconnect | C | nowhere |  |

## 13 Organisations and people

| Feature | | Where it is | Note |
|---|---|---|---|
| Sign in, sign out, change password | A | `service/app.py, service/security.py` |  |
| Public sign-up and email check | C | nowhere | An admin makes accounts |
| Forgotten password | C | nowhere |  |
| Two-step sign-in (MFA) | C | nowhere |  |
| Profiles | B | `frontend/src/pages/account.tsx` | Name, role, password |
| Organisations and workspaces | C | nowhere | One team per installation |
| Invitations | C | nowhere |  |
| Roles | A | `service/security.py (MAY)` | Four roles |
| Close an account | A | `service/app.py (PATCH /api/users)` |  |
| Session list and sign out one device | B | `service/security.py` | Password change ends all others |
| Tenant isolation | C | nowhere |  |

## 14 Audit and Security

| Feature | | Where it is | Note |
|---|---|---|---|
| Sign-ins and failed tries | A | `service/app.py` |  |
| Uploads, runs, decisions, account changes | A | `service/app.py` |  |
| Evidence access | B | `service/app.py` | Logged during a review, not while reading |
| Configuration and integration activity | C | nowhere | Nothing to log yet |
| Cross-site request protection | A | `service/app.py (signed_in, Guard)` |  |
| Rate limits | B | `service/security.py` | Sign-in only |
| Input checks | A | `service/shapes.py` |  |
| File security | A | `service/handed_in.py, ingest/anything/sources.py` |  |
| Secret masking | A | `guardrails/redactor.py` |  |
| Tamper-evident log | A | `service/security.py (AuditLog)` |  |
| Security event monitoring | C | nowhere |  |
| Least privilege | A | `service/security.py, tools/readonly_proxy.py` |  |
| Search and filter the log | C | nowhere | Paging only |

## 15 Benchmark Lab

| Feature | | Where it is | Note |
|---|---|---|---|
| Root cause accuracy, by kind | A | `docs/results/summary.json` |  |
| Top-3 accuracy on public failures | A | `bench/rcaeval.py` |  |
| False alarms and missed faults | B | `bench/detection.py` | Measured, not on the page |
| Precision and recall | B | `bench/detection.py` | Can be worked out from the same runs |
| Evidence attribution accuracy | C | nowhere |  |
| Confidence calibration | A | `frontend/src/components/benchmarks/built.tsx` |  |
| Unseen scenarios | A | `frontend/src/components/benchmarks/public.tsx` |  |
| Time, memory and throughput | B | `bench/scale.py` | Measured offline |
| Cost per investigation | B | `telemetry/usage_tracker.py` | Calls and tokens per run |
| Compare versions and settings | B | `bench/suite.py` | Files, no page to choose from |

## S6 Collection and live monitoring

| Feature | | Where it is | Note |
|---|---|---|---|
| Read-only collection agent | C | nowhere |  |
| Authenticated ingestion gateway | C | nowhere |  |
| Event pipeline with retry and backpressure | C | nowhere |  |
| Heartbeats and collector health | C | nowhere |  |
| Scheduled checks | B | `service/runs.py (_watch)` | Looks for a new day in data projects |
| Data retention | C | nowhere |  |

## S7 Detection methods

| Feature | | Where it is | Note |
|---|---|---|---|
| Robust Z-score and MAD | A | `secant_court/detect.py` |  |
| CUSUM | A | `secant_court/trend.py` |  |
| Seasonal levels | A | `secant_court/trend.py` | Weekday |
| IQR, EWMA | C | nowhere | Add only if a test shows a gain |
| Isolation Forest | B | `bench/detection.py` | Compared, not used: more false alarms |
| One-Class SVM, LOF, autoencoder, forecast residuals | C | nowhere |  |
| Gradual, sudden, silent and on-off faults | A | `secant_court/detect.py, telemetry.py` |  |
| Severity apart from confidence | A | `secant_court/observe.py, belief.py` |  |
| Anomaly confidence apart from cause confidence | B | `secant_court/detect.py` | Distance is known, no stated chance |

## S8 Database

| Feature | | Where it is | Note |
|---|---|---|---|
| Migrations | A | `service/database.py` | Numbered files, each once |
| SQLite schema for 14 tables | A | `service/migrations/001_start.sql` |  |
| PostgreSQL | C | nowhere |  |
| Tables for organisations, assets, signals, comments | C | nowhere |  |
| Backup steps | A | `docs/database.md` | By hand |
| Rollback of a migration | C | nowhere | Restore the backup |
| Separate store for readings | C | nowhere |  |

## S9 and S10 API and scale

| Feature | | Where it is | Note |
|---|---|---|---|
| Every console request has a real API | A | `tests/test_web.py` | A test compares them |
| API description kept up to date | A | `/api/openapi.json, docs/api.md` |  |
| Live updates | A | `service/app.py (events)` | Runs only; lists ask every 3 seconds |
| Loading, failure and empty states | A | `frontend/src/components/ui/states.tsx` |  |
| Background work with a limit | A | `service/runs.py` | One process, up to 8 workers |
| Bounded queue | B | `service/runs.py` | Workers are limited, the waiting line is not |
| Paging | B | `service/app.py` | Limits; only the audit log can go further back |
| Many organisations at once | C | nowhere |  |

## S4 Design system

| Feature | | Where it is | Note |
|---|---|---|---|
| Shared components and tokens | A | `frontend/src/components/ui/, styles/tokens.css` |  |
| Light and dark | A | `frontend/src/styles/tokens.css` |  |
| Phone, tablet and desktop | A | `frontend/e2e/walk.ts (sizes)` |  |
| Low-poly, origami and glass look | C | nowhere | No earlier picture of it found |
| Balanced palette without much purple | B | `frontend/src/styles/tokens.css` | Cyan, violet, amber, green; no coral, mint or pink |
| Low motion for those who ask | A | `frontend/src/styles/motion.css` |  |
