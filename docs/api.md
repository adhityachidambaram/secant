# API

The console uses this API and nothing else. The full machine-readable description is served at `/api/openapi.json`, without signing in.

## In one minute

```bash
python -m service add-user mira --role admin          # asks for a password
python -m service add-project path/to/project         # the folder that holds secant.yaml
python -m service serve                               # http://127.0.0.1:8460
```

```bash
B=http://127.0.0.1:8460
curl -s -c jar -H 'Content-Type: application/json' -d '{"name":"mira","password":"..."}' $B/api/session
#  {"name":"mira","role":"admin","may":["check","manage","read"],"csrf":"..."}
curl -s -b jar -H "X-CSRF-Token: $CSRF" -H 'Content-Type: application/json' -d '{"day":"2026-12-21"}' $B/api/projects/1/check
curl -N -b jar $B/api/runs/1/events                   # every step, live
```

## Roles

| Role | Read | Start checks | Decide on a plan | People, projects, audit |
|---|:--:|:--:|:--:|:--:|
| viewer | yes | | | |
| investigator | yes | yes | | |
| approver | yes | yes | yes | |
| admin | yes | yes | **no** | yes |

An admin hands out rights and so can't use the strongest one.

## Routes

| Method | Path | Needs | What it does |
|---|---|---|---|
| POST | `/api/session` | nothing | Sign in. Five wrong tries in 15 minutes and the name is paused |
| GET | `/api/session` | signed in | Who am I, what may I do, my CSRF token |
| DELETE | `/api/session` | signed in | Sign out |
| POST | `/api/session/password` | signed in | Change my password; my other sessions end |
| GET | `/api/users` | admin | Everybody with an account |
| POST | `/api/users` | admin | Give somebody an account |
| PATCH | `/api/users/{user_id}` | admin | Change a role, close or reopen an account. Never one's own |
| GET | `/api/projects` | read | Projects, each with its last run |
| POST | `/api/projects` | admin | Let Secant read a project |
| POST | `/api/projects/{project_id}/check` | check | Look at one business day. `day` left out means the newest. Answers 202 with a run |
| GET | `/api/examples` | read | The practice incidents that come with Secant |
| POST | `/api/examples/{name}` | check | Investigate one practice incident. Answers 202 with a run |
| POST | `/api/uploads` | check | Investigate files handed in: `files`, each a `path` and its `content` in base64, 10 MB together at most. Answers 202 with a run |
| POST | `/api/intake` | check | Open an intake: files come one by one, then the investigation starts. Returns its `id` and the limits. Three open ones a person, each kept for a day |
| PUT | `/api/intake/{intake_id}/files` | check | One file as it is, in the body, with its name in `path`. 200 MB a file, 500 MB and 200 files together. Returns its kind, its SHA-256, and whether Secant can read it |
| DELETE | `/api/intake/{intake_id}/files` | check | Take the file `path` out again |
| POST | `/api/intake/{intake_id}/start` | check | Investigate the files, the `description` in one's own words, or both. Answers 202 with a run |
| GET | `/api/runs` | read | Runs, newest first. `state`, `limit` |
| GET | `/api/runs/{run_id}` | read | How a run stands |
| GET | `/api/runs/{run_id}/events` | read | Every step as server-sent events. Takes `after` or `Last-Event-ID` to go on after a break |
| GET | `/api/runs/{run_id}/breakdown` | read | What the run took from its evidence: files with their status, moments with file and line, parts and links, readings out of range, what was assumed, not used and missing |
| GET | `/api/incidents` | read | Incidents, newest first. `status`, `limit` |
| GET | `/api/incidents/{incident_id}` | read | One incident with package, drawing data, decisions, checks after the fix. `version` for an older one |
| GET | `/api/incidents/{incident_id}/evidence/{evidence_id}` | read | One piece of evidence, word for word. With `X-Review-Ticket` it counts as opened for that review |
| GET | `/api/incidents/{incident_id}/trace` | read | Every step of the investigation, hash-chained |
| GET | `/api/incidents/{incident_id}/report.{form}` | read | The package as one file, `json` or `html` |
| GET | `/api/incidents/{incident_id}/desk` | read | Number, owner and who could be it, hand-overs, comments, linked incidents, others with the same cause |
| PUT | `/api/incidents/{incident_id}/owner` | check | Give it to `owner`, or to nobody with `null` |
| POST | `/api/incidents/{incident_id}/comments` | check | Write a comment. It is never changed or deleted |
| POST | `/api/incidents/{incident_id}/links` | check | Link the incident `other`, by its number: `same cause`, `came from` or `related` |
| DELETE | `/api/incidents/{incident_id}/links/{link_id}` | check | Take a link off |
| GET | `/api/notifications` | read | What happened to incidents one owns or wrote about |
| POST | `/api/notifications/read` | read | Mark one's own as read, up to the id `upto` |
| GET | `/api/incidents/{incident_id}/without` | read | What Secant would have said if one source had been missing. `version`. `state` is `none` until somebody asked |
| POST | `/api/incidents/{incident_id}/without` | check | Ask the engine again on copies of the evidence, each time with one source left out. Changes nothing about the incident. Answers 202 |
| POST | `/api/incidents/{incident_id}/review` | decide | Start a review: a ticket that works once |
| POST | `/api/incidents/{incident_id}/decision` | decide | `approve`, `reject` or `send_back`, with a reason |
| POST | `/api/incidents/{incident_id}/verify` | check | After the fix: run the planned checks on the day again. Answers 202 with a run |
| GET | `/api/assets` | read | Watched servers: when each last sent readings, the newest ones, open signals, what it needs |
| POST | `/api/assets` | admin | Watch a server. Returns the key for its collector, this once |
| POST | `/api/assets/{asset_id}/key` | admin | A new key. The old one stops working at once |
| PUT | `/api/assets/{asset_id}/uses` | admin | Which other watched servers it needs: `uses`, their ids |
| DELETE | `/api/assets/{asset_id}` | admin | Stop watching. Its signals stay readable |
| GET | `/api/assets/{asset_id}/readings` | read | Its readings of the last `hours` (1 to 168), thinned for drawing, with the usual level and the limit |
| GET | `/api/signals` | read | What was noticed about the servers, newest first. `open`, `limit` |
| POST | `/api/signals/{signal_id}/investigate` | check | Investigate a signal with the readings of its server and those it is linked to. Answers 202 with a run |
| POST | `/api/collect` | collector key | Readings of one server: `measure`, `at` in seconds since 1970, `value`. At most 2,000 a call and 60 calls a minute |
| GET | `/api/knowledge` | read | Search playbooks and decided incidents. `q`, `limit` |
| GET | `/api/benchmarks` | read | What was measured, from `docs/results/summary.json` |
| GET | `/api/benchmarks/more` | read | Versions of the engine, ways to notice, speed, language models and the live detector, from the other files in `docs/results/` |
| GET | `/api/audit` | admin | Who did what, and the first line whose seal doesn't fit. `words` (all of them must be in the line), `who`, `action`, `since`, `until`, `before`, `limit` |
| GET | `/api/health` | nothing | Is it up, database version, scope level, runs waiting |

## Handing in large files

```bash
I=$(curl -s -b jar -H "X-CSRF-Token: $CSRF" -X POST $B/api/intake | python -c "import json,sys; print(json.load(sys.stdin)['id'])")
curl -s -b jar -H "X-CSRF-Token: $CSRF" -T app.log "$B/api/intake/$I/files?path=logs/app.log"
curl -s -b jar -H "X-CSRF-Token: $CSRF" -H 'Content-Type: application/json' -d '{"description":"Orders stopped at 14:05."}' $B/api/intake/$I/start
```

## Approving takes four steps

1. `POST …/review` returns `ticket`, `plan_hash`, `must_open`, and `obstacle` if nobody can approve this package.
2. `GET …/evidence/{id}` with `X-Review-Ticket` for every id in `must_open`.
3. `POST …/decision` with the ticket, the same `plan_hash` and a reason.
4. A person carries out the plan, outside Secant. Then `POST …/verify`.

Refused with 409: a used or expired ticket, somebody else's ticket, evidence not opened, a package that changed since, a package whose evidence no longer matches, a cause that isn't settled.

## Rules for every request

- **Cookie** `secant` (`__Host-secant` behind HTTPS): HttpOnly, SameSite=Strict.
- **`X-CSRF-Token`** on everything that isn't a GET.
- **`/api/collect` is different:** no cookie, but `Authorization: Bearer sck_…`. That key can send readings of its one server and nothing else.
- **Body** at most 64 KB, 14 MB for `/api/uploads`, or one file of an intake. Unknown fields are refused.
- **Host** must be on `SECANT_HOSTS`. A reverse proxy has to pass the original `Host`.
- **Errors** look like `{"error": "what to do", "reference": "a1b2c3d4e5f6"}`. The same reference is in the log and in the `X-Reference` header.

| Status | Meaning |
|---|---|
| 401 | Not signed in, or wrong name or password |
| 403 | No right to it, a missing CSRF token, or a request from another site |
| 404 | No such thing |
| 409 | It exists, but this doesn't fit its state |
| 413 | Too large, or no length given |
| 422 | A field is missing or wrong |
| 429 | Too many failed sign-ins |

There is no route that applies a fix. That isn't a missing feature.
