# Builder package for e4dba7d (secant-round4.zip)

Not merged, not pushed. 52 patches on team main eca814e. The previous review was of 2e70cb9; the answers to its findings are in ../../2e70cb9/builder-answer.md.

## Files here
- diff_since_2e70cb9.patch: everything changed since the last reviewed version (recordings left out; no author names or emails).
- diff_code_since_main.patch: the code changes (secant_court, ingest, tests) against public main.
- key_files.txt: source files that changed since 2e70cb9.
- extra_test.py, crash_test.py: my own checks for report 6 (an extra readings file; an empty-headed CSV, deep JSON, a 30,000-column CSV).
- guard_run.log: the full guard set against round 3's zip on 8617b53, with the lone-upgrade rule still on (near 51 of 99). After taking it back, the outage part was run again: near 89 of 99, every group better or the same, GUARD: pass. The warehouse and older parts do not touch that rule.
- fresh_swE.json (main), fresh_sw3b.json (round 3b), fresh_swR2.json (this version): the round 5 fresh test, per case.

## What changed since 2e70cb9
1. F1: a fix recorded after the trouble started is not named (REMEDY titles after onset+10 min); other late changes are marked as late, so never sure.
2. F2/F3: the ledger's doubt no longer closes the case as a false alarm; with strong doubt and nothing supporting the alarm, the answer is "report and ledger disagree", LOW.
3. F4: a late edit whose time can't be squared with the run is neither cleared nor certain (time_conflict caps the certainty).
4. F5: a generated pod suffix needs a digit or consonants only, so X-worker is no longer read as a copy of X.
5. Changes are tied to a failure by their recorded old and new values first (mechanism.py), the title only when values say nothing; a value echoed in errors names the change; a specific change beside a broad one is not named.
6. A server whose own errors are only access denials, with exactly one caller denied: the caller is named.
7. Report 6: an extra readings file whose nodes the traces don't know is set aside and listed as unused; each file is read on its own, so an unreadable, header-only, very deep or very wide file is set aside and the rest is judged; with no spans, logs or telemetry (alert and map only) nothing is named.

## How I ran things
- `python3 -m pytest -q` → 807 passed.
- `GUARD_TMP=/tmp/guard_new KIT_WORKERS=3 python3 SECANT_RESEARCH/breaking_kit/guard_all.py --code .` → GUARD: pass (log here).
- `python3 SECANT_RESEARCH/breaking_kit/make_cases.py --recordings round5/recordings --base round5/base --cases /tmp/c5 --deploys --round3 --words --values`, then `python3 run_kit.py --code <version> --cases /tmp/c5 --out <file>` for main, round 3b and this version.

## Results (mine, not the examiner's)
| | Main | Round 3b | This |
|---|--:|--:|--:|
| Right, of 1,173 fresh cases | 102 | 990 | 1,006 |
| Sure and wrong | 3 | 12 | 0 |
| Two outages at once, every cause mentioned (of 54) | 0 | 36 | 36 |
| One-cause outages with an extra name (of 1,079) | 0 | 37 | 37 |

## What I am least sure of
- The set-aside rule for extra readings (assemble.py `_set_aside_unplaced`) trusts the traces' list of services. A real extra file whose host names differ from the traces only by spelling would be dropped too.
- The values-first rule (mechanism.py) works on before/after values in my own made-up change lists; real change logs often have none, and then it falls back to titles.
- The ledger rules (observe.py `ledger_in_doubt`) were built on warehouse cases I generated; report 7 says "all is well" still comes out when the ledger was built from the same wrong data, and I have not fixed that in this version.
- A lone upgrade near the trouble is still listed, not named (report 6 item 4 stays open): naming it blamed harmless upgrades.
- Two recordings of the fifth fresh set hung and are missing.
