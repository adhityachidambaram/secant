# The incident desk

28 December 2026. Patch 0005 in `secant-platform-desk.zip`, on top of the slices before. Not merged, not pushed.
(In the plan this is slice 3.)

## What works now

- **A number for every incident**, such as INC-2026-000001. Incidents from before get theirs in the order they were opened. A new version of the answer keeps the number.
- **An owner:** take an incident on, give it to somebody, or to nobody. Every hand-over stays readable.
- **Comments.** They stay as written. Passwords and keys in them are masked before they are stored.
- **Links between incidents:** same cause, came from, or belongs together. Secant points out others where it named the same cause; a person decides whether to link them.
- **A bell** in the top bar: an incident was given to you, or somebody commented, decided, or investigated it again.
- **The list** shows number, owner and comments, and can show only yours or those of nobody.
- **None of it is evidence.** A test checks that the answer is the same before and after a comment.

## Files

- **Created:** `service/desk.py`, `service/migrations/003_desk.sql`, `tests/test_desk.py`, in `frontend/src/`: `components/warroom/desk.tsx`, `app/notes-menu.tsx`, `lib/desk.ts` and its test.
- **Changed:** `service/app.py`, `runs.py`, `shapes.py`, the War Room, the incident list, the top bar, docs, `web/`.
- **Not touched:** the engine, the approval rules.

## Database (your yes of 28 December)

- **5 new tables:** `incident_numbers`, `assignments`, `comments`, `incident_links`, `notifications`. No table that was there is changed.
- A database in use is copied whole to `secant-before-003.db` first, as in the live signals step.

## API

`GET /api/incidents/{id}/desk`, `PUT …/owner`, `POST …/comments`, `POST …/links`, `DELETE …/links/{link}`, `GET /api/notifications`, `POST /api/notifications/read`

## Security

- Changing anything here needs the right to investigate. A read-only account can look.
- Everybody reads only their own notes.
- Every step is in the audit log. The log says that a comment was written, not what it says.

## Tests, with what came out

| Check | Result |
|---|---|
| All Python tests, on your team's newest main (f62ff8f) | 915 passed, 0 failed (908 before) |
| Console tests | 46 passed (43 before) |
| Incidents from before the step | numbered in the order they were opened; the database copied first |
| Type check, code style, build | clean |
| A look in a browser, `npm run e2e` | **not done**: no browser can be started where this was built |

**Live signals, tried for real since the last zip:** a program on the cloud computer took a third of the memory. The signal came within 3 minutes ("Memory in use went up from about 4% to 39%"). One press on Investigate made an incident in under a second: likely cause, medium confidence, with the note that readings show where a fault sits and not why.

## Limits

- Notes appear only inside Secant. There is no email or phone message.
- Files can't be added to an incident that exists. Hand them in on their own and link the two incidents.
- A comment can't be corrected. Write another one.

## Next

The infrastructure map: the watched servers and what needs what, in 3D, with the parts a fault can reach.
