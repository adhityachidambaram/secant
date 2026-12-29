# Slice 1: Universal Intake and Decomposition

28 December 2026. One patch on team main eca814e, in `secant-platform-slice1.zip`. Not merged, not pushed.

## What works now

- **Universal Intake page:** drop files or a folder, one by one up to 200 MB each, 500 MB and 200 files together.
- **Each file is checked as it arrives:** kind (by its first bytes, not its name), checksum, copies, and whether Secant can read it.
- **Description in your own words:** alone or beside the files.
- **Decomposition page:** for every run and incident. Files and what became of them, events with file and line, parts and links, readings out of range, what was assumed, not used or is missing.
- **Files that make no incident:** listed with the reason.

## Files

- **Inspected:** `service/`, `ingest/`, `secant_court/bundle.py`, `telemetry.py`, `frontend/src/`, `frontend/e2e/`, `tests/`, `docs/`.
- **Created:** `service/intake.py`, `service/breakdown.py`, `tests/test_intake.py`, `tests/test_breakdown.py`, and in `frontend/src/`: `pages/intake.tsx`, `pages/breakdown.tsx`, `pages/run-breakdown.tsx`, `components/breakdown/`, `hooks/use-intake.ts`, `lib/breakdown.ts`, `lib/breakdown.test.ts`.
- **Changed:** `service/app.py`, `runs.py`, `shapes.py`, `picture.py`, nine files of the console with its README and browser walk, `docs/api.md`, `features.md`, `database.md`, two older tests, and the built pages in `web/`.
- **Not touched:** `secant_court/`, `ingest/anything/`, `SECANT_RESEARCH/`.

## Architecture, database, API

- **Architecture:** files still become one evidence folder and go through the same engine. The decomposition is read from that folder and can't stop a run.
- **Database:** no change. Two new folders in `data/`: `intake/` (waiting files, a day at most) and `breakdowns/` (one small file per run).
- **New routes:** `POST /api/intake`, `PUT` and `DELETE /api/intake/{id}/files`, `POST /api/intake/{id}/start`, `GET /api/runs/{id}/breakdown`.

## Tests, with what came out

| Check | Result |
|---|---|
| All Python tests, main with this patch | 851 passed, 0 failed (806 before) |
| All Python tests, main with round 4 and this patch | 852 passed, 0 failed |
| Console tests | 19 passed (9 before) |
| Type check, code style | clean |
| Running service: 4 small files | incident |
| Running service: a description alone | incident |
| Running service: one picture alone | refused, with the reason |
| Running service: a 190 MB log and 4 files | incident in 12 seconds, at most 167 MB of memory |
| Browser walk (`npm run e2e`) | **not run**: no browser can be started where this was built. New steps are written |

## Limits

- PDFs, pictures, network traces and Office files are kept and listed, not read.
- Of a very large log only a part is read. The page then says "Read in part".
- The file and line are found by searching for the words again. Without a match the line is left out.
- A deploy that is only named inside a sentence of the description is not listed as a change yet.
- The new pages have today's look. The 3D look is slice 2 and waits for a yes.

## Security

- Only people who may start checks can hand files in. Each intake belongs to one person.
- Names can't leave the folder. Size and number are limited while a file arrives, and a broken upload leaves nothing.
- Secrets are masked and planted instructions withheld before anything is shown.
- Nothing here can approve or carry out a repair.

## Next

The new look (slice 2) and live signals (slices 3 and 4). Both wait for a yes, see `WAITING_FOR_PRIYA.md`.
