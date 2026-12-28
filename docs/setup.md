# Setup

## One command

Needs Python 3.13. Git is needed to read a project's history. Node 22.18 or newer only for changing the console (`frontend/`): `npm ci`, `npm run dev`, and `npm run build`, which writes `web/`.

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1      # Windows
```

```bash
./setup.sh                                              # Linux, macOS, Git Bash
```

`-ExecutionPolicy Bypass` counts for this one call only. Without it, a new Windows refuses to run any script.

It makes `.venv`, installs the packages Secant runs on from PyPI and runs `scripts/check_setup.py`, which uses every part once and says what to do if one doesn't work. The tests and the benchmark need a few more: `python -m pip install -r requirements-dev.txt`. If PyPI doesn't answer in time, run the script again; what it already has isn't fetched twice.

**Then use the Python in `.venv`.** Your usual one doesn't have the packages. Wherever a document says `python`, write one of these, or activate the environment once per terminal:

| System | Python | Activate |
|---|---|---|
| Windows | `.venv\Scripts\python` | `.venv\Scripts\activate` |
| Linux, macOS | `.venv/bin/python` | `source .venv/bin/activate` |

## Try it: a company you can break

```bash
python -m demo.web
```

- Opens a small parcel company at `http://localhost:8470`, without a sign-in. Click a fault, watch the investigation, decide, repair, check.

The same from the keyboard, with accounts for every role:

```bash
python -m demo.live
```

- Opens a small parcel company with twelve quiet nights behind it, and the console at `http://localhost:8460`.
- Prints the accounts and a password made for this run.
- Type `break discount`, then `night`. Secant finds the day by itself within a few seconds.

More in [demo.md](demo.md).

## One incident from the command line

```bash
python -m agent --bundle bundles/full_03_sql_error --out outputs/try --level 2
```

Writes `approval_package.json`, `approval_package.html`, `evidence_store.json`, `reasoning_trace.json` and `usage.json`. The page opens without a server.

`python -m agent.run_suite` does this for every folder in `bundles/`.

### An incident in another format

`--bundle` takes a file, a folder or a zip. There is no format to follow. To see how it was understood before anything is investigated:

```bash
python -m ingest read --bundle path/to/incident --out runs/understood
```

- **Files:** JSON, JSON Lines, YAML, CSV, SQL, diffs, `git log`, plain logs, Markdown or text notes, DuckDB and Parquet, and zips of these.
- **Google Cloud:** `gcloud logging read --format=json`, rows of `INFORMATION_SCHEMA.JOBS`, Airflow's task instances from Composer, a Cloud Monitoring webhook, Service Health events.
- **Helpful, none of it required:** what the alert said and when, which job reads what, the runs, the changes with their time, the logs. The more is there, the more can be tested.
- **Needed:** at least one time. Without any, Secant refuses in one line.
- `source.json` in the output lists what was understood, assumed and not used. The approval package shows the same under *How the evidence was read*.
- **More words:** if your platform calls something by a name that isn't recognised, add it to `ingest/anything/names.yaml`. No code changes.

## Your own project

Write one file, `secant.yaml`. Secant opens what is named in it and nothing else.

```yaml
name: parcel-shop
report:
  job: revenue_dashboard      # what people look at
  reads: daily_revenue        # the table behind it
  value: revenue              # the number that is checked
  deadline: "08:00"
  due_days_later: 1
warehouse: warehouse.duckdb   # opened read-only
models: models                # one SELECT per file, the file name is the table
loaders:                      # jobs that are not SQL, and what they write
  load_shipments: [raw_shipments]
runs: runs.jsonl              # job, day, status, start, error
logs: [logs/pipeline.jsonl]
ledger: ledger.csv            # day,value from an independent source
```

| Field | Needed | Without it |
|---|---|---|
| `name`, `report`, `warehouse` | yes | |
| `ledger` | no | Causes can still be found, never at HIGH, and a changed query stays a lead: nobody can say which of the two numbers is right |
| `runs`, `logs` | no | Failures and their messages aren't known |
| `telemetry` | no | `time,<node>_<measure>,…` as CSV |
| `shared` | no | Jobs that share a region, an API or an account can't be blamed on it |
| `files` | no | For files outside `models/`: which jobs they can affect |
| `contract` | no | The owner's own calculation of the number and the alternatives to try |
| `past_incidents` | no | No precedent test |
| `history_days` | no | 14 |
| `utc_offset` | no | `+00:00` |

```bash
python -m ingest check --project path/to/secant.yaml              # newest day, exit code 1 when something is off
python -m ingest check --project path/to/secant.yaml --day 2026-12-21 --level 2 --out outputs/mine
```

## The service

```bash
python -m service add-user mira --role admin
python -m service add-user jo --role approver
python -m service add-project path/to/project
python -m service serve
```

Look at new days by itself: `SECANT_WATCH_SECONDS=60`.

## Live readings of servers

1. Monitoring, Connections, **Add a server**. The page shows the start command with its key, once.
2. Copy `collector/secant_collector.py` to the server. It is one file and needs only Python 3.9.
3. Look at what it would send, without sending: `python3 secant_collector.py --show`
4. Start it:

```bash
SECANT_URL=https://secant.example SECANT_COLLECTOR_KEY=sck_... python3 secant_collector.py --connect localhost:5432
```

- **It reads:** processor, memory, swap, load, disk space, disk and network traffic. With `--connect HOST:PORT` also how long that place takes to answer. Nothing about programs, files or people.
- **It never takes orders.** It only sends, every 10 seconds, or as `--every` says.
- **HTTPS is needed** from another computer. The collector refuses to send its key over plain HTTP, except to its own computer.
- **If Secant doesn't answer,** it keeps the readings and sends them later, up to 6 hours old.
- **Clocks:** a reading from more than 2 minutes ahead is refused, so keep the clocks right.
- **Kept:** every reading for 7 days, one line an hour for 90 days, in `readings.db`.
- **Tried on Linux.** The Windows part has been written but not run on Windows yet.
- **Memory alone or a disk alone** is seldom enough for a cause. The investigation then says so.

## Docker

```bash
docker compose run --rm add-user mira --role admin
PROJECT=/path/to/project docker compose run --rm add-project
PROJECT=/path/to/project docker compose up --build
```

- The project is mounted read-only. The container's own file system is read-only too, it has no capabilities and runs as user 10001.
- `docker compose --profile test run --rm --build suite` runs tests, sample incidents and a small benchmark.
- **Not verified:** the image has not been built on the development machine, because Docker wasn't running there.

## Settings

Copy `.env.example`. Nothing in it is required. Docker compose reads `.env` by itself; a shell needs `set -a; . ./.env; set +a`.

| Variable | Default | Meaning |
|---|---|---|
| `SECANT_LEVEL` | 1 | 1 finds the cause and stops. 2 also prepares a remedy |
| `SECANT_LOG_LEVEL` | WARNING | One JSON object per line on stderr |
| `SECANT_LLM_PROVIDER` | gemini | `gemini` or `ollama`. Optional |
| `SECANT_MODEL_ID` | gemini-2.5-flash | |
| `SECANT_API_KEY` | empty | Without a key Secant works without a model |
| `SECANT_OLLAMA_URL` | `http://127.0.0.1:11434` | |
| `SECANT_DATA` | data | The only folder the service writes to |
| `SECANT_HOSTS` | 127.0.0.1,localhost | Names the service answers to |
| `SECANT_HTTPS` | 0 | 1 behind HTTPS |
| `SECANT_SESSION_HOURS` | 8 | |
| `SECANT_REVIEW_MINUTES` | 20 | How long a review stays open |
| `SECANT_WATCH_SECONDS` | 0 | Look for a new day this often. 0: only when asked |
| `SECANT_SIGNAL_SECONDS` | 10 | Look at the readings of servers this often. 0: take them and never look |
| `SECANT_URL` | not set | Only for the collector: where Secant is |
| `SECANT_COLLECTOR_KEY` | not set | Only for the collector: the key of its server |
| `SECANT_WORKERS` | 2 | Investigations at the same time |
| `SECANT_NEW_PASSWORD` | not set | For scripted setups, instead of the question from `add-user` |

Budgets and confidence limits are in `config/budgets.yaml`, model settings in `config/model_config.yaml`. The words by which Secant sorts leads are in `config/concerns.yaml` (parts of a platform and how they fail) and `config/notices.yaml` (what a change says it does to the numbers). Add your platform's own names there.

## Behind a reverse proxy

- Pass the original `Host`, and put its name on `SECANT_HOSTS`.
- Set `SECANT_HTTPS=1`.
- Switch buffering off for `/api/runs/*/events`, or progress arrives all at once.

## When something doesn't work

| What you see | What to do |
|---|---|
| `another Secant service already uses …` | Stop the other one, or choose another `SECANT_DATA` |
| `[SECANT] stopped: …` | The message names the field in `secant.yaml` or the file that is missing |
| The page says it is out of date | Reload it. The session ended or the service was started again |
| Sign-in says "too many failed tries" | Wait 15 minutes |
| 400 with `Invalid host header` | The name isn't on `SECANT_HOSTS` |
| `not available` in a package | The project didn't give that source. The list says which |
