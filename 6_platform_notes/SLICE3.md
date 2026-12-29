# Slice 3: live signals

28 December 2026. Patch 0003 in `secant-platform-slice3.zip`, on top of slices 1 and 2. Not merged, not pushed.
(In the plan this is slice 4, the small version: Linux collector, live signals, signal to incident.)

## What works now

- **Add a server** on the new page Signal Observatory. The page shows a start command with a key, once.
- **A small collector** (one file, only Python needed) sends 12 numbers every 10 seconds: processor, memory, disk, traffic and so on. It takes no orders and changes nothing.
- **Charts** of every number, with the usual level and the limit, for 1 hour, 6 hours or 1 day.
- **Signals**, noticed in four ways: over a limit, out of the usual range, filling up, silent. A signal names no cause.
- **One button, Investigate**, turns a signal into an incident with the same engine, evidence and doubts as any other.
- **Servers stand on the Command Center** as islands, with their real state.

## Files

- **Read first:** the service, its database step, the engine's reader for readings, the console's pages and tests.
- **Created:** `collector/secant_collector.py`, `service/assets.py`, `service/readings.py`, `service/watching.py`, `service/migrations/002_signals.sql`, `bench/signals.py`, `docs/live_signals.md`, `docs/results/signals.json`, `tests/test_signals.py`, in `frontend/src/`: `pages/signals.tsx`, `components/signals/` (three files), `lib/signals.ts` and its test.
- **Changed:** `service/app.py`, `database.py`, `settings.py`, `shapes.py`, Command Center, menu, docs, `web/`.
- **Not touched:** `secant_court/`, `ingest/anything/`, `SECANT_RESEARCH/`.

## Database (your yes of 28 December)

- **4 new tables:** `assets`, `asset_links`, `collector_keys`, `signals`. No table that was there is changed.
- **Before the step** a database in use is copied whole to `secant-before-002.db` and checked. If that fails, nothing changes.
- **Readings** go into a file of their own, `readings.db`: every reading for 7 days, one line an hour for 90 days.

## API

`GET/POST /api/assets`, `DELETE /api/assets/{id}`, `POST …/key`, `PUT …/uses`, `GET …/readings`, `GET /api/signals`, `POST /api/signals/{id}/investigate`, `POST /api/collect`

## Security

- The key of a collector can send readings of its one server and nothing else. Only its hash is stored. A new key makes the old one useless at once.
- The collector refuses to send its key without HTTPS, except to its own computer.
- At most 60 calls a minute and 2,000 readings a call. Readings with a wrong clock are refused and the reason is said.
- Only an admin adds servers. A read-only account can look, and can't start an investigation.

## Tests, with what came out

| Check | Result |
|---|---|
| All Python tests | 893 passed, 0 failed (851 before) |
| Console tests | 41 passed (35 before) |
| An old database gets the step | copied first, every old table and row the same |
| A real collector sends to a real service that is down at first | all 8 readings arrive, the early ones too |
| A signal on made-up readings, investigated | an incident that names the right server of two |
| The collector on the cloud computer where this was built | ran for over half an hour in all, with two restarts, and noticed the load of these tests by itself |
| Type check, code style, build | clean |
| A look in a browser, `npm run e2e` | **not done**: no browser can be started where this was built |

How well it notices, on 60 made-up servers (seed 20270418, `docs/live_signals.md`):

| | A limit of 90% | Three times the spread | Secant |
|---|---|---|---|
| Signals a day on a healthy server, after three days | 0 | 29 | 0.5 |
| The same in the first three days | 0 | 29 | 5.3 |
| Full processor seen | 60 of 60 | 60 of 60 | 60 of 60 |
| Answers four times as slow | 0 of 60 | 60 of 60 | 60 of 60 |
| Traffic stops | 0 of 60 | 17 of 60 | 35 of 60 |
| Memory leak, disk filling up | 6 and 0 of 60 | 60 and 60 of 60 | 60 and 60 of 60, after about 90 minutes |

## Limits

- **The first three days are noisy:** about 5 signals a day on a healthy server, until it knows each hour of the day.
- **Windows:** that part of the collector is written and has never run on Windows.
- **No server of the team is connected.** That needs its own yes.
- **Readings alone** never prove a cause. Memory alone or a disk alone mostly ends in "not enough evidence".
- **An investigation needs 40 minutes of readings** from before the signal.
- **Not there yet:** logs from servers, more than one collector per server, Prometheus as a source, messages when a signal opens.

## Next

Extras for the Replay Lab and the Benchmark Lab, then the incident desk: numbers, owners, comments, links.
