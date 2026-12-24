# Runbook

For whoever keeps Secant running, and for whoever takes it over.

## Every day

| When | Do | Good looks like |
|---|---|---|
| Morning | Open the desk | New incidents wait for a decision; no run says "Did not finish" |
| Weekly | `python -m service check-audit` | "none changed or removed", exit code 0 |
| Weekly | Back up `data/secant.db` and, elsewhere, `data/audit.key` | [How](database.md#backup) |
| After an update | `python scripts/check_setup.py` | "Ready." |

Is it alive? `GET /api/health` answers without signing in. Logs are one JSON object per line on stderr; set `SECANT_LOG_LEVEL=INFO` to see runs.

## An incident

1. **Investigator** opens it and reads the headline, the suspects and "What is not known".
2. If the answer isn't settled, look up the first line under "What to look at next", then check the day again.
3. **Approver** opens the evidence, gives a reason, and approves, rejects or sends back.
4. **An engineer** carries out the plan, outside Secant.
5. **Investigator** presses "Check the fix". The incident closes when every check passes.

## When something is wrong

| Sign | Likely cause | Do |
|---|---|---|
| A run did not finish | The project couldn't be read. The run says what was missing | Correct `secant.yaml` or the export, check again |
| "Only N days … were copied" or "table … was not copied" | A table is very large | Nothing, unless a test needed older days. The package names what is missing |
| Many answers at LOW | No ledger, or logs missing | Read "Not available here" in the package |
| The ledger disagrees every day | Report and ledger count different things | Describe the report's rule in the metric contract, field `contract` in `secant.yaml` |
| Healthy days are reported | The day-to-day spread changed | Look at the measurement that is named. The usual spread is learned from the days before and follows by itself |
| `check-audit` names a line | The database was edited by hand, or restored with another key | Keep both files, compare with the backup, find out who |
| Service won't start: "already uses" | A second process on the same data folder | Stop one of them |
| Someone left the team | | Sign in as admin, open People, close the account. Open sessions end |

A run that was cut off by a restart is closed as failed. Runs that only waited are taken up again.

## Changing it

| To | Do | Then |
|---|---|---|
| Add a failure class | One YAML file: [guide](adding_a_failure_class.md) | `python -m pytest tests/test_playbooks.py -q` |
| Mask another kind of secret | `config/redaction_patterns.yaml` | `python -m pytest tests/test_redaction.py -q` |
| Change a tool or its description | Edit it, then renew `tools/tools_manifest.lock.json` in the same review | Start fails until the lock fits |
| Change budgets or caps | `config/budgets.yaml` | Score again before and after |
| Change a rule of the engine | `secant_court/` | See below |
| Change the database | A new file in `service/migrations/` | Never edit an old one |

**Before a rule of the engine goes in,** score both versions on the training sets and on one new seed, with and without a ledger:

```bash
python -m bench.suite build --out runs/new --seed 20270101 --n 2
python -m bench.suite score --incidents runs/new --out runs/after.json --final --strict
python -m bench.suite score --incidents runs/new --out runs/before.json --final --code path/to/old/version
python -m bench.suite compare --first runs/before.json --second runs/after.json --out runs/difference.json
```

- A rule that wins some cases and makes one settled answer wrong isn't worth it.
- A seed that was looked at isn't unseen any more. Write it into [benchmarks.md](benchmarks.md#what-these-numbers-dont-say).
- After a change to the tests' meaning, fit the stated chances again: `python -m bench.train_belief --help`.

## Handing over

Read in this order, about an hour:

1. [README](../README.md)
2. [Design in four pages](design_document.md)
3. Run `python -m demo.live` and break the company twice
4. [Architecture](architecture.md)
5. `secant_court/court.py`, then `secant_court/repair.py`. Everything else hangs on these two
6. [Ledger of changes](transformation_ledger.md): what was tried, what failed

**Rules that must survive any handover**
- Tools can only read. No route applies a fix.
- Every run ends at `pending_human_approval`.
- A model may propose, never decide.
- No incident id, table name or expected answer in the engine.
- What wasn't tested is said to be not tested.
