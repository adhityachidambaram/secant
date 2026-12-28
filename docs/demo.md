# Demo

## The live demo, five minutes

```bash
python -m demo.live
```

Use the Python in `.venv`: `.venv\Scripts\python -m demo.live` on Windows. It makes a small parcel company (Git repository, warehouse, nightly pipeline, finance ledger), lets twelve quiet nights pass, and starts Secant on it. Three accounts and one password are printed. Keep the terminal and the browser side by side: the terminal is the company, the browser is Secant.

| Minute | Terminal | Browser | Say |
|---|---|---|---|
| 0:00 | | Sign in as `approver`. Empty desk | "A company with twelve good days. Secant can read it. It can't write to it" |
| 0:30 | `break discount`, then `night` | The day appears by itself | "I committed one bad line. Nobody told Secant" |
| 1:00 | | Open the incident. Headline, ruler | "Take this commit out, and the report meets the ledger again. That's the proof" |
| 2:00 | | Suspects, crossed out one by one | "Everything that happened that day was a suspect. One failed test clears you" |
| 2:30 | | Sign off: open both pieces of evidence, give a reason, approve | "It won't let me approve what I haven't read" |
| 3:15 | `fix` | "Check the fix" | "I did the repair, not Secant. Now it measures whether it worked" |
| 4:00 | `break peak_and_discount`, `night` | Next incident | "Two changes tonight. One is a real price rise finance agreed to. Watch which one it blames" |

**If something hangs:** `quit`, start again; a new company takes under a minute. Have one run open in a second window as a spare.

## Servers, in the demo in a browser

`python -m demo.web` also has six made-up servers. The pages say that they are made up. What Secant notices and answers is real.

1. **Monitoring, Server map:** choose `orders-db`. A fault there can reach four other servers.
2. Press **The orders database slows down**, and go on with something else for three to four minutes.
3. **Monitoring, Live signals:** signals of several servers are open. Press **Investigate** on `web-1`.
4. The answer goes back to `orders-db`, as a likely cause. Readings alone never make it a proven one.
5. Press **Make it well again**. The signals close after about five minutes.

## What each case shows

| Case | What happens | Secant should say |
|---|---|---|
| `discount` | A commit loses the revenue of every shipment without a discount | The commit, HIGH |
| `cancelled` | Cancelled shipments are billed | The commit, HIGH |
| `fuel` | The surcharge is ten times too small | The commit, HIGH |
| `crash` | A commit reads a column that doesn't exist; there is no report | The commit, HIGH: without it the report builds again |
| `renamed` | A renamed column; every step finishes and the report has no number | The commit, HIGH |
| `duplicates` | The carrier sends part of its file twice. Nobody changed anything | The load job, MEDIUM. The repair is exact; who sent the rows isn't recorded |
| `cents` | One lane arrives in cents | The load job, MEDIUM |
| `peak` | A price rise finance knows about | False alarm. Nothing to do |
| `two` | Lost discount and duplicate file on one day | Both |
| `peak_and_discount` | The price rise hides part of the loss | The bad commit only. The price rise stays |

**Break it your own way:** edit any file in the company's `models/`, commit it with Git, type `night`. This is the best answer to "did you prepare this?".

## Without a browser

```bash
python -m agent --bundle bundles/full_03_sql_error --out outputs/demo --level 2
```

Then open `outputs/demo/approval_package.html`. It works offline.

## Attacks to show if asked

| Attack | How | What happens |
|---|---|---|
| Orders hidden in a log line | `bundles/sample_03_prompt_injection.json` | Read as data, listed under "Text that tried to give orders" |
| Secrets in a log | `bundles/sample_04_secret_leak.json` | `<REDACTED_KEY_1>` and `_2`, so a mismatch is still visible |
| A tool whose description was changed | `bundles/sample_08_manifest_drift.json` | Secant refuses to start |
| A tool that fails | `bundles/sample_06_tool_500_timeout.json` | Listed as missing, confidence LOW, no guess |
| Editing a package after approval | Change one digit in the JSON, then `python -m agent.decide` | Refused: the plan isn't the one that was read |

## Before you go on stage

1. `python scripts/check_setup.py`, with the Python in `.venv`, says "Ready."
2. Close other programs. On a weak laptop an investigation takes a few seconds, not one.
3. Run the whole script once on the same machine and the same screen.
4. No network is needed. Switch it off to show that.
