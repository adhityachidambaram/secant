# Slice 8: extras for the Replay Lab and the Benchmark Lab

28 December 2026. Patch 0004 in `secant-platform-slice8.zip`, on top of slices 1 to 3. Not merged, not pushed.

## What works now

- **Replay Lab, "If less had been known":** one button asks the engine again on copies of the same evidence, each time with one source left out.
  - First it leaves nothing out: does the same plan come out again, to the last character?
  - Then it hides the cause it named, as if nobody had written that change down. Does it blame an innocent change?
  - Then every other source: changes, logs, runs, tables, ledger, copied rows, queries, readings and so on, if they are there.
  - The incident, its package and its approval stay as they are.
- **Benchmark Lab, "Compare":** choose two versions of the engine, with or without a ledger, and see them side by side, kind by kind. Below it, the engine beside language models.
- **Benchmark Lab, "Alarms and speed":** false alarms and missed faults, for live servers and for odd days in a table, against two common rules. And how long an investigation takes on a larger platform.
- **Every number is read from the result files** in `docs/results/`. If a file is missing, its table is missing too.

## Files

- **Created:** `service/without.py`, `service/measured.py`, `tests/test_without.py`, in `frontend/src/`: `components/replay/less-known.tsx`, `components/benchmarks/more.tsx`, `lib/labs.test.ts`.
- **Changed:** `service/app.py`, `runs.py`, `shapes.py`, both lab pages, docs, `web/`.
- **Not touched:** the engine, the database, the result files that were there.

## API

`GET` and `POST /api/incidents/{id}/without`, `GET /api/benchmarks/more`

## Security

- The comparison works on copies in a temporary folder that goes away. A test checks that the original files are the same afterwards, byte for byte.
- Starting it needs the right to investigate. It is written to the audit log. Two at a time at most.

## Tests, with what came out

| Check | Result |
|---|---|
| All Python tests | 908 passed, 0 failed (893 before). The first full run had 1 failure, a list in a test that lacked the new request; fixed and run again |
| Console tests | 43 passed (41 before) |
| Practice incident "SQL error", asked again with less | same plan with everything; less sure without the ledger or the copied rows; with the culprit hidden it names only where it broke and blames no other change |
| All four patches on a fresh copy of main | the same files as here |
| All four patches on top of round 5 of the engine | 910 passed, 0 failed |
| Type check, code style, build | clean |
| A look in a browser, `npm run e2e` | **not done**: no browser can be started where this was built |

## Limits

- One comparison takes about two seconds a source, so up to half a minute.
- The numbers in the Benchmark Lab are those in the repository. After a new round of the engine they have to be measured again.
- Memory use and cost per investigation are not measured yet.

## Next

The incident desk: numbers like INC-2026-000001, an owner, comments and links. Its tables are part of the step you said yes to.
