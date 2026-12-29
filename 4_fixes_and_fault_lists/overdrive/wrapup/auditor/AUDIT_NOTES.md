# Audit notes on the code, unfinished

## How it's built, as far as I read
- **Two ways in:** a native evidence folder (alert, jobs, runs, changes, metrics, sql, ledger, logs, snapshot.duckdb), or any bundle of files, which `ingest/anything` turns into that native folder.
- **The court (`secant_court/`):** fixed rules, no model. It runs tests T1 to T10, then builds "worlds" (the data with some edits undone), replays the SQL in a read-only DuckDB and compares with the ledger.
- **The agent (`agent/`):** a graph around the court that writes the evidence store and the approval package.
- **Guardrails (`guardrails/`):** looks for planted orders, masks secrets, limits tools to reading.
- **The service (`service/`):** FastAPI with SQLite and 2 workers.
- **Public door:** `python -m agent --bundle X --out Y`. The court alone: `secant_court.court.investigate(folder)`.

## Assumptions that break
- The ledger is right and there's one row per day (A5, S7).
- Few edits are at fault: at most 3 (B3), and they don't sit next to each other (B1).
- Effects of several faults add up (B2). In SQL they often multiply.
- A table with a day and a number is a measurement (A1).
- Reading a file always ends soon. No time limit covers reading (A2, A3, A4, S1 to S3).

## What held
- **Links and paths:** links in a folder or a tar aren't followed, and paths that leave an archive aren't read. No file appeared outside.
- **Hostile YAML code and too wide tables:** refused, the rest is still judged.
- **SQL (12 tries):** no file was written, no outside file was read. Endless and huge queries were stopped after 20 s each.
- **Planted orders:** 7 orders and 3 kinds of forged blame lines didn't change the answer. A forged "the ledger is provisional" note didn't either.
- **But not noticed as orders:** one in German, one with spaced letters, one worded politely. They counted as ordinary errors.
- **Many harmless edits:** 1 fault beside 40, 80 or 160 harmless edits was found right each time, in 0.7 to 1.2 s.

## Single speed and memory measurements
| Case | Time | Memory |
|---|---|---|
| Ordinary small bundle | 3 to 4 s | about 95 MB |
| 40 edits that all move the total | 1.3 s | not noted |
| 80 such edits | 5.9 s | 148 MB |
| 150 such edits | 56 s | 397 MB |
| 1,500 spans with no parent | 0.6 s | not noted |
| 49 MB of JSON | 31.7 s | 843 MB |

## Not proven, only ideas to try
- Two uploads that hang could block both workers of the service.
- Five wrong tries could lock out any account by its name.
- `read_json` seems to follow links in a native folder.
- The lock on the tools covers name, signature and description, not the code.
- Temporary files may stay behind after a kill.
- The requirement files carry no hashes.

## Not read
explain, remedy, verify, package, next_step, oddrows, trend, detect, agent/investigate, diagnoser, remediator, review, ingest/export, scan, cloud, bench/, SECANT_RESEARCH/.
