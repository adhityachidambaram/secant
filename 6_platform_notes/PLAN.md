# Secant platform: the plan

28 December 2026. Based on the audit in `AUDIT.md` (team main, commit eca814e).

## In short

- Secant already does the hard half: it finds the cause, proves it on a copy and stops for a person.
- What is missing is the platform around it: live servers, tracking by several people, organisations, and the new look.
- The engine stays as it is. New parts feed it through one door, the same door uploaded files use today.
- First slice: **universal intake and problem decomposition**. It needs no new package and no database change.
- Building all 15 dashboards well is more work than the hackathon has room for. The table of slices says what to leave for later.

## What the judges look at

From the organisers' FAQ, question 74: 17 points, plus 7 more for Level 2.

| The FAQ says | So for us |
|---|---|
| Q75, Q79: judges may change incident files, bring unseen ones, leave evidence out | Showing what Secant made of any file is worth the most |
| Point 6: every conclusion traceable to its evidence | Say which file and line a finding came from |
| Points 10 and 11: messy data, and saying what is uncertain | Show what was assumed, not read and missing |
| Point 3: tell real incidents from false alarms | Live signals help here |
| Q61: a graphical interface isn't mandatory | The look helps point 17 (demo), and only that point |
| Q77: a live cloud gives no advantage by itself | AWS, Google Cloud and Azure connectors can wait |
| Nothing about sign-up, organisations or two-step sign-in | These can wait too |

**Dates:** Level 2 closes on 29 December at 11:59 PM IST. The final is on 5 January at IIT Madras, with its problem statement released there. Read on the Unstop page on 28 December.

## How the parts fit

```mermaid
flowchart LR
  H[Servers, databases, containers] -->|read only| C[Collector]
  C -->|sends out, with its own key| G[Gateway]
  F[Files and a description] --> I[Universal intake]
  G --> R[(Readings store)]
  R --> S[Signal detection]
  S -->|abnormal| B[Evidence folder]
  I --> B
  B --> E[Secant engine, unchanged]
  E --> P[Approval package]
  P --> T[Incidents, approvals, audit]
  T --> D[Dashboards]
  R --> D
```

| Module | Job | Owns | Must not |
|---|---|---|---|
| `service/intake.py` | Take files in, any size it can stream | `data/handed_in/` | Read what the files mean |
| `service/breakdown.py` | Say what the engine made of the files | One small file per run | Decide anything |
| `collector/` | Read one server, send readings out | Nothing on the server | Write, or run a command sent to it |
| `service/gateway.py` | Check the collector's key, take readings in | Collector keys (only their hash) | Trust names or times it is sent |
| `service/signals.py` | Find abnormal readings, open a signal | Readings store | Name a cause |
| `secant_court/`, `ingest/`, `agent/` | Find and prove the cause | Evidence | Know about any dashboard |
| `service/desk.py` | Numbers, owners, comments, links of incidents | Main database | Change a package or a decision |
| `service/tenants.py` | Organisations and who belongs to them | Main database | Be skipped by any query |

**The one door:** everything becomes an evidence folder. `read_any(folder, out)` makes one from files, `run_secant(bundle)` investigates it. Both exist today.

## The 15 dashboards

| Brief | Today | What is added | Slice |
|---|---|---|---|
| 01 Command Center | Works, without servers | Servers, active signals, 3D core | 2, 4 |
| 02 Infrastructure Universe | Pipeline map of one incident | Map of all connected parts, in 3D | 5 |
| 03 Signal Observatory | Detection works on files | Live charts, signals, signal to incident | 4 |
| 04 Universal Intake | Upload up to 10 MB in a window | Own page, streaming, type check, description | **1** |
| 05 Problem Decomposition | Engine does it, nobody sees it | Own page: files, timeline, parts, assumptions, gaps | **1** |
| 06 Incident Tracking | Search, status, versions | INC numbers, owner, comments, links, more evidence | 3 |
| 07 War Room | Works | Link to the decomposition; comments | 1, 3 |
| 08 Causal Graph | Works | Seen and assumed links drawn apart; time slider | 3 |
| 09 Replay Lab | Works | Leave evidence out and compare | 8 |
| 10 Remediation | Works at Level 2 | Follow a fix until it is checked | 3 |
| 11 Approvals | Works | Nothing needed | none |
| 12 Integration Center | One kind: data projects | Linux, Prometheus, PostgreSQL, Docker first | 4, 6 |
| 13 Organisations and people | Accounts and roles | Organisations, invitations, two-step sign-in | 7 |
| 14 Audit and Security | Works | Search, integration events, limits per route | 3, 7 |
| 15 Benchmark Lab | Works | False alarms, speed, compare versions | 8 |

## Order of work

Every slice works end to end: data in, stored, shown, tested.

| # | Slice | Size | Needs your yes | For the hackathon? |
|---|---|---|---|---|
| 1 | Universal intake and problem decomposition | Medium | No | **Yes, first** |
| 2 | New look: balanced colours, low-poly shapes, 3D core | Medium | Packages A | Yes, for the demo |
| 3 | Incident desk: INC numbers, owner, comments, links | Medium | Database step 2 | If time is left |
| 4 | Linux collector, live signals, signal to incident | Large | Database step 2, a collector on one server | **Yes, a small version** |
| 5 | Infrastructure map in 3D | Medium | Packages A, slice 4 first | Only if slice 4 is solid |
| 6 | More connectors: Prometheus, PostgreSQL, Docker | Large | Packages B | One at most |
| 7 | Organisations, sign-up, email, two-step sign-in | Very large | Database step 3, a mail account | No |
| 8 | Replay and benchmark extras | Medium | No | No |
| 9 | PostgreSQL, object storage, event queue | Very large | Packages C | No |
| 10 | Load, security and recovery tests of all of it | Large | No | A part after each slice |

**Too big to finish well for the hackathon:**
- Slice 7: one forgotten filter shows one company's data to another. It needs its own security round.
- Slice 9: it changes every query, and today's load doesn't need it.
- AWS, Google Cloud, Azure, Windows, Kubernetes, Kafka, RabbitMQ, MongoDB, MySQL, Redis: each needs a real account or server to test on.
- Autoencoders and other learned detectors: the project's own test of an isolation forest saw more drifts in table sizes, but at eight times the false alarms.

**Recommended:** the Level 2 entry comes first. Slice 1 can go in before the deadline if the team wants it. The small version of 4, then 2, come after the entry is in, for the final.

## Database

Stay on SQLite for now. Add tables, change none.

| Step | New tables | With slice |
|---|---|---|
| 1 (today) | 14 tables | in use |
| 2 | `incident_numbers`, `assignments`, `comments`, `incident_links`, `notifications` | 3 |
| 2 | `assets`, `asset_links`, `sources`, `collector_keys`, `signals` | 4 |
| 3 | `organizations`, `memberships`, `workspaces`, `invitations`, `mfa` and an `organization_id` on every top table | 7 |

- **Readings** go into a file of their own, `readings.db`, so heavy traffic can't slow approvals. Raw readings are kept 7 days, hourly ones 90 days.
- **Credentials** are not stored in slice 4: a source names an environment variable that holds the secret.
- **Before each step** the service copies `secant.db` to `secant-before-<step>.db` and checks the copy.
- **Going back:** stop the service, put the copy back, start the older version. Approvals made in between would be lost, so the copy's time is shown.
- **Your history stays:** packages, decisions and the audit log are never rewritten. The database itself refuses it.

**Later, to PostgreSQL:**
1. Stop the service and copy the SQLite file.
2. Make the same tables in PostgreSQL and copy row by row.
3. Compare the number of rows and a checksum per table, and check the audit chain again.
4. Start on PostgreSQL and keep the SQLite file untouched. If a check fails, start on SQLite again.

## API

Same rules as today: sign-in cookie, CSRF token, role check on the server, unknown fields refused.

| Slice | Request | Who | Answer |
|---|---|---|---|
| 1 | `POST /api/intake` | investigator | An open intake: id, limits |
| 1 | `PUT /api/intake/{id}/files?path=` (raw bytes) | the same person | Size, SHA-256, kind, can it be read, copy of |
| 1 | `DELETE /api/intake/{id}/files?path=` | the same person | The intake |
| 1 | `POST /api/intake/{id}/start` with a description | the same person | The run |
| 1 | `GET /api/runs/{id}/breakdown` | reader | Files, timeline, parts, readings, assumptions, gaps |
| 3 | `PATCH /api/incidents/{id}/desk` | investigator | Owner, links |
| 3 | `GET, POST /api/incidents/{id}/comments` | reader, investigator | Comments, only ever added |
| 4 | `POST /api/collect/readings` | a collector's key | How many were taken, how long to wait |
| 4 | `GET, POST, DELETE /api/sources`, `POST /api/sources/{id}/test` | admin | Health, last reading, the test's real result |
| 4 | `GET /api/signals`, `GET /api/signals/live` | reader | Abnormal readings, as they happen |
| 4 | `POST /api/signals/{id}/investigate` | investigator | The run |
| 5 | `GET /api/assets` | reader | Parts and links, each marked seen or assumed |

## Packages and services to approve

Licences of the npm and PyPI packages were read from their registries today. Those marked * are from general knowledge and should be checked before use.

| Set | Package | For | Licence | My view |
|---|---|---|---|---|
| A | `three` | 3D scenes | MIT | Yes |
| A | `@react-three/fiber` | Three.js inside React | MIT | Yes. Works with our React 19.3 |
| A | `@types/three` | Types, building only | MIT * | Yes |
| A | `motion` (new name of Framer Motion) | Movement of panels | MIT | Yes, small |
| – | `@react-three/drei` | Ready-made 3D helpers | MIT | Skip: brings over 20 packages, and some parts load files from other sites, which our security rule blocks |
| – | GSAP | Movement | Its own free licence, not open source | Skip: Motion covers it |
| B | `psycopg` | Read PostgreSQL's health | LGPL-3.0 | Yes, when slice 6 starts |
| B | `pypdf` | Text of PDFs in the intake | BSD-3-Clause | Yes, when wanted |
| B | `pillow` and `pytesseract` with Tesseract * | Text in screenshots | MIT-CMU, Apache-2.0 | Later |
| C | PostgreSQL * | Database for many teams | PostgreSQL licence | After the hackathon |
| C | Redis or Valkey * | Queue of events | Redis changed its licence; Valkey is BSD | After. SQLite is enough for a few servers |
| C | OpenTelemetry Collector *, Prometheus * | Standard collectors | Apache-2.0 | Accept their data, don't ship them |
| C | `cryptography` | Stored credentials | Apache-2.0 or BSD-3-Clause | With slice 7 |
| C | `boto3` | Object storage and AWS | Apache-2.0 | After |

- **No package needed** for: slices 1, 3 and 4, two-step sign-in, sending mail, reading Prometheus.
- shadcn/ui, Zustand, TanStack Query and Tailwind: the console already uses them, or the parts they're made of.

## The look

- The brief says "previously established". I looked in the repo's docs, the shared folder and the earlier chats, and found no picture of it.
- So I go by the brief's words: low-poly and paper-fold shapes, glass panels, cyan, turquoise, coral, soft orange, mint, ice blue, warm pink, a little lavender.
- Red, amber and green keep their meaning: critical, waiting, checked. No decoration uses them.
- 3D only where it helps to find something: the core on the first page and the infrastructure map. A flat list always says the same.

## What the engine's side would have to change

For the thread that owns `secant_court/` and `ingest/anything/`. Nothing here blocks slice 1.

1. Keep file and line with each record in the evidence folder. Until then the decomposition page searches the files for the text.
2. Write `manifest.json` also when a bundle is refused.
3. Split `ingest/anything/sources.py` into one adapter per format, with a list to add to.
4. Mark each link of the pipeline map as stated or assumed.
5. Read a change that stands inside a sentence. "Checkout started failing at 14:05, right after the 13:58 deploy of payment-api" gives the alert at 14:05, but the 13:58 deploy is not listed as a change.

## Feature completion matrix

After the five dashboards, 28 December 2026. Priya asked for fewer dashboards: the 15 are now five with tabs, see `FIVE.md`. Priya designs the look.

| Feature | Status | Evidence | Remaining work |
|---|---|---|---|
| Infrastructure connection | PARTIALLY IMPLEMENTED | `collector/secant_collector.py`: Linux servers, tried on the cloud computer; `ingest/project.py`: data projects | Windows never run; databases, containers, cloud; a server of the team |
| Live monitoring | TESTED (in the slice 3 zip, not merged) | `service/readings.py`, `assets.py`, `tests/test_signals.py`: 40 tests | Logs and traces from servers, messages when a signal opens. The page was not looked at in a browser |
| Universal upload | TESTED (in the slice 1 zip, not merged) | `service/intake.py`, `tests/test_intake.py`: 31 tests; a 190 MB log on a running service | PDFs, pictures and network traces are kept and listed, not read. The page was not looked at in a browser |
| Evidence decomposition | TESTED (in the slice 1 zip, not merged) | `service/breakdown.py`, `tests/test_breakdown.py`: 14 tests; `frontend/src/lib/breakdown.test.ts`: 10 tests | Links marked one by one as stated or assumed. The page was not looked at in a browser |
| Abnormal signal detection | TESTED (in the slice 3 zip, not merged) | `service/watching.py`; measured on 60 made-up servers, `docs/live_signals.md` | Fewer false signals in the first three days; real servers over days |
| Incident tracking | TESTED (in the desk zip, not merged) | `service/desk.py`, `tests/test_desk.py`: 7 tests; `frontend/src/lib/desk.test.ts` | Adding files to an incident; messages outside Secant. The page was not looked at in a browser |
| User registration | NOT STARTED | An admin adds people | Slice 7 |
| Organization management | NOT STARTED | One team per installation | Slice 7 |
| War Room | TESTED (not merged) | `war-room.tsx`; drawn with real answers in `tests/test_pages.py`; comments and links | A look in a browser |
| Causal graph | TESTED (in the five zip, not merged) | `causal-graph.tsx`, `graph-time.ts` with 5 tests: a slider through time | Assumed links drawn apart; a look in a browser |
| New look and 3D core | TESTED (in the slice 2 zip, not merged) | `frontend/src/lib/look.test.ts`, `scene.test.ts`: 16 tests | A look in a browser |
| Infrastructure map in 3D | TESTED (in the map zip, not merged) | `frontend/src/lib/map.ts`, `map.test.ts`, `scene.test.ts`; tried for real in the demo | A look in a browser; connections found by themselves; more kinds |
| Replay Lab: ask again with less evidence | TESTED (in the slice 8 zip, not merged) | `service/without.py`, `tests/test_without.py` | A look in a browser |
| Benchmark Lab: compare, alarms, speed | TESTED (in the slice 8 zip, not merged) | `service/measured.py`, `tests/test_without.py`, `frontend/src/lib/labs.test.ts` | Memory use, cost per investigation |
| Approval workflow | TESTED | `tests/test_service.py` passes | None |
| Audit | TESTED (search in the five zip, not merged) | `tests/test_service.py`, `tests/test_audit_search.py`: 11 tests | Reading of evidence outside a review is not logged |
| Five dashboards with tabs | TESTED (in the five zip, not merged) | `nav.ts`, `nav.test.ts`, `tests/test_pages.py` | Priya's design; a look in a browser |
| Load and recovery | TESTED (in the five zip, not merged) | `bench/load.py`, `docs/results/load.json`, `tests/test_load.py` | More than 50 servers, hours instead of minutes, a power cut |
