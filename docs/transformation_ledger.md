# Transformation Ledger

One line per finished and checked piece of work. Anything not in "Done" is not done.

## Status

| Phase | State |
|---|---|
| A. Audit | Done: [report](01_project_intelligence_report.md) |
| B. Research mapping | Done: [matrix](02_transformation_plan.md) |
| C. Architecture | Done: [architecture](architecture.md), with the picture before and after |
| D. Feature priorities | Done: [decisions](02_transformation_plan.md), [what exists](features.md) |
| E. Plan | Done |
| F. Core implementation | Done |
| G. Advanced intelligence | Done. One part of an outside set is scored; the others are not |
| H. Console | Done: `frontend/`, built into `web/`, and the same page as one file |
| I. Security | Done: [architecture](architecture.md), [testing](testing.md) |
| J. Testing and benchmarks | Done: [testing](testing.md), [benchmarks](benchmarks.md). What was not run is listed below |
| K. Documents | Done |
| L. Submission | Slides and documents done. Handing in is the team's step |

## Done

| # | Change | Files | Checked by |
|--:|---|---|---|
| 0 | Backup of the untouched project | `archive/original_2026-12-24.zip` | 380 files counted |
| 1 | Nothing is shared between runs any more: each hearing has its own context, budget and redactor | `secant_court/context.py`, `bundle.py`, `dual_llm/llm_client.py` | `test_agent_safety`: parallel runs |
| 2 | A broken Court gives LOW and "not tested", never an unproven MEDIUM | `agent/court.py`, `agent/graph.py` | `test_a_court_that_breaks_...` |
| 3 | The planner sees opaque handles only; no name from the incident reaches a planning prompt | `dual_llm/planner.py` | prompts captured with planted names |
| 4 | Damaged files, odd encodings, odd clocks and unknown fields are read or reported, never fatal | `secant_court/files.py`, `tools/evidence_folder.py` | `test_agent_safety`, `test_secant_court` |
| 5 | The approval covers the whole package and the evidence store, not a part of it | `agent/gate.py`, `agent/decide.py` | every edit voids the approval |
| 6 | One set of playbooks for the agent and the Court; the draft for an unknown failure uses the same format | `playbooks/`, `schemas/playbook_schema.py`, `secant_court/books.py`, `package.py` | the draft is loaded and matches the error |
| 7 | The SQL guard is DuckDB's own parser, not a pattern | `secant_court/sqlguard.py` | write, file and multi-statement cases |
| 8 | **Possible worlds:** a change is guilty only when the repaired number needs it taken out | `secant_court/repair.py`, `trial.py` | 18 incident families, `test_repair_engine` |
| 9 | Exact row repairs (duplicates, new values, unit slips) and healthy days as stand-ins | `secant_court/mend.py`, `oddrows.py` | same |
| 10 | One edit of a stacked query is undone alone; stacks are searched by bisection; edits that hide each other are found together | `secant_court/edits.py`, `undo.py` | up to 64 edits, bound checked |
| 11 | The copy must rebuild a healthy day first, otherwise a repair proves nothing | `secant_court/drift.py` | tampered snapshot |
| 12 | A report built before its input arrived is recognised from the run order | `secant_court/explain.py` | `late_load` family |
| 13 | An owner's metric contract: independent calculation, what-ifs, known gaps, tolerance | `secant_court/contract.py` | the team's worked example: 6050 + 3950 + 2000 |
| 14 | "What to check next", ranked by the uncertainty each answer removes | `secant_court/next_step.py` | `test_repair_engine` |
| 15 | Level 2 remedy: one step per cause, only the faulty edit is taken out, risk counted from reasons, reverse for every step | `secant_court/remedy.py` | replayed on the copy |
| 16 | Read-only check after the fix, planned before it | `secant_court/verify.py` | fixed, unfixed, over-fixed and history-changing exports |
| 17 | Every repair number is a stored evidence record and a cited claim | `secant_court/court.py`, `claims.py` | claims rendered from evidence |
| 18 | One benchmark for any version of the engine, with paired statistics and whole families resampled | `bench/suite.py`, `bench/stats.py` | `test_bench` |
| 19 | Learned belief: the chance that an answer is right, and a list of names for unsettled answers. It never decides. | `secant_court/belief.py`, `bench/train_belief.py` | judged on families it never saw |
| 20 | Slow drift is seen (CUSUM on the gap to the ledger and on table means) | `secant_court/trend.py` | `bench/detection.py` |
| 21 | **Real projects:** Git, DuckDB, run list, logs and ledger are read into an evidence folder; no alert is needed | `ingest/` | `test_ingest`, 20 company incidents |
| 22 | A small company to watch and to break live | `demo/shop.py` | nine cases, eight edits never tuned on |
| 23 | Telemetry as a second kind of evidence: supports a suspect, never convicts; alone it stays at MEDIUM | `secant_court/telemetry.py`, `where.py` | `test_telemetry` |
| 24 | Reader and scorer for RCAEval, with the published BARO scorer beside ours | `bench/rcaeval.py` | run on the 375 failures of RE1 and on 90 of RE2: [benchmarks.md](benchmarks.md#data-we-didnt-make) |
| 25 | Language-model baselines: one call, an agent that reads step by step, and the model as a proposer | `bench/models.py` | local Qwen 2.5 3B and 7B |
| 26 | The Court's answer has a typed contract, and the approval package refuses anything else | `schemas/court_package.py`, `approval_package.py` | every incident of a 348 set validated |
| 27 | One list of causes: the named cause, then every other one the repair cannot do without. Plan, headline, pages and probability all read it | `secant_court/court.py`, `repair.py`, `remedy.py` | two-fault incidents, `test_agent_safety` |
| 28 | Every named cause has a claim that points at stored evidence, and no claim says more than the verdict | `secant_court/claims.py`, `explain.py`, `observe.py` | `test_a_package_never_says_more_than_its_verdict` |
| 29 | Without a ledger the fix is held against what the copy showed; a change that alone makes a report build is proven even then | `secant_court/verify.py`, `repair.py` | two no-ledger cases in `test_ingest` |
| 30 | **Service:** accounts with roles, projects, runs with live progress, incidents with versions, review and decision, after-fix check, search, audit | `service/` | `test_service` |
| 31 | Approval needs a signed-in approver, a one-time ticket, the evidence opened first, and the exact plan that was reviewed | `service/review.py`, `security.py` | replayed ticket, changed plan, wrong role |
| 32 | The audit log is a chain of keyed hashes; the key is kept outside the database | `service/security.py` | an edited line is found |
| 33 | **Console** on the live API: undo ruler, dependency drawing, timeline, table history, suspects, claims, evidence, plan, sign-off | `web/` | `test_web`, looked at in the browser |
| 34 | The offline page shows the same things in the same order and the same words | `report/` | `test_approval_page`, `test_web` compares the word lists |
| 35 | Live demo: the company and the service together, faults typed in the terminal | `demo/live.py` | run by hand |
| 36 | A slipped unit is repaired exactly even when only one kind of row slipped | `secant_court/oddrows.py` | `one_kind_of_row` incidents |
| 37 | A slip counts only when the whole spread of values moved, not only their average | `secant_court/oddrows.py` | `test_an_average_that_lands_on_a_unit_factor_...` |
| 38 | A change whose undo makes the number worse never leads, unless the repair needs it | `secant_court/repair.py`, `decide.py` | three tests from incidents that failed |
| 39 | How far off counts as wrong is learned from healthy days. The same rule raises the alert and judges the repair | `secant_court/tolerance.py`, `ingest/scan.py` | a 0.13% error is found and traced |
| 40 | A rough estimate cannot rule out a change that is smaller than its own error | `secant_court/repair.py` | `test_an_estimate_does_not_rule_out_...` |
| 41 | Without a ledger, a query edit whose undo moves the number stays a lead; its undo is prepared under a condition only the owner can confirm | `secant_court/decide.py`, `remedy.py` | `test_no_ledger` |
| 42 | A missing report that exactly one undo builds again counts as repaired, whatever number it then shows | `secant_court/repair.py` | `test_a_report_that_one_undo_builds_again_...` |
| 43 | A number that corrected itself is a false alarm nobody confirmed: MEDIUM, no stated chance | `secant_court/decide.py` | `test_a_number_that_corrected_itself_...` |
| 44 | Scoring without a ledger (`--disable LEDGER`) and a strict mode that fails on a wrong settled answer, a cleared true cause, a crash or a leak | `bench/suite.py` | `test_bench` |
| 45 | A change that a settled repair also needs gets a chance of its own; the learned belief was fitted again | `secant_court/belief.py`, `belief.json` | families never seen |
| 46 | The package says how many days of history it really holds | `secant_court/bundle.py` | `test_ingest` |
| 47 | A table of more than five million copied rows costs days of history, not the whole table | `ingest/warehouse.py` | `test_a_very_large_table_costs_days_and_not_the_proof` |
| 48 | One script measures everything that is published and writes the tables | `bench/publish.py`, `docs/results/` | dry run on 15 incidents |
| 49 | Setup in one command, a check of every part, compose file, pipeline for GitHub | `setup.*`, `scripts/`, `Dockerfile`, `docker-compose.yml`, `.github/` | see "Not verified" below |
| 50 | Documents rewritten from the code: README, architecture, features, API, database, setup, runbook, testing, benchmarks, research, design, demo, questions and answers | `docs/` | `test_docs` |
| 51 | One measurement on a seed nobody had used: both versions, with and without a ledger, each test switched off, stated chances, drift, size | `docs/results/`, [benchmarks.md](benchmarks.md) | tables are made from the results |
| 52 | Ten slides with notes | `docs/secant_slides.pptx`, `docs/secant_slides.pdf` | every slide looked at, numbers compared with the results |
| 53 | Box labels in the pipeline picture are measured, not guessed, so names are no longer cut | `web/js/graph.js` | looked at in the browser |
| 54 | Sample packages made again; the usage declaration now shows time, engine and versions | `outputs/`, `scripts/usage_declaration.py` | 17 bundles, none failed |
| 55 | The number of questions an investigation may ask grows with the number of tables: 400, plus 10 for each | `secant_court/context.py`, `court.py` | `test_a_large_platform_leaves_enough_...`; a company with 404 models; all 591 incidents run again, no answer changed |
| 56 | Large platforms stay readable: the way to the report is shown, the rest is folded | `web/js/`, `report/html_renderer.py` | `test_approval_page`; a company with 400 models looked at in the browser |
| 57 | Technical dossier, made from the code and the stored results | `scripts/dossier.py`, `docs/secant_dossier.html`, `docs/secant_dossier.pdf` | every section looked at, light and as PDF |
| 58 | Every command answers wrong input in one line that names the file, the field or the setting. A wrong `SECANT_LEVEL` stops the start; before, it silently meant level 1 | `schemas/problems.py`, `agent/`, `harness/`, `ingest/`, `service/`, `bench/suite.py` | `test_commands` |
| 59 | The same line endings on every computer, so the shell scripts run and the engine's mark is equal everywhere | `.gitattributes` | a trial clone, see [testing.md](testing.md#a-fresh-copy) |
| 60 | The quick start names the Python in `.venv` and gets past the script lock of a new Windows; the demo and the setup check say so when the wrong Python is used | `README.md`, `docs/setup.md`, `docs/demo.md`, `demo/__init__.py`, `scripts/check_setup.py` | `test_commands`; started with a Python that lacks the packages |
| 61 | The engine's mark ignores line endings, and every text file has the same ones. Before, a clone would have shown another mark than the published results for the same code | `secant_court/court.py`, 265 files | `test_the_engines_mark_is_the_same_in_every_checkout`; both versions measured again, so results and code carry one mark |
| 62 | An incident in any format is translated into the evidence folder the engine reads. Records are recognised by what they hold; unknown columns by their values. Nothing that looks like the answer is read | `ingest/anything/`, `tools/evidence_folder.py` | `test_any_bundle`; the same incidents in five formats, see [benchmarks.md](benchmarks.md#the-same-incidents-in-other-formats) |
| 63 | Google Cloud's own export formats, and incidents made of them: a role removed, BigQuery quota and rate limit, Composer memory and packages, a region outage | `ingest/anything/cloud.py`, `bench/scenarios/cloud.py` | `test_any_bundle`; [benchmarks.md](benchmarks.md#google-cloud) |
| 64 | A change that only gives a right is not linked to a refusal. Quota and rate limits belong to class 7. A change that reaches several failed jobs explains all of them. Everyday words such as "table" are no link | `secant_court/words.py`, `explain.py`, `playbooks/` | development incidents: same results as before, Google Cloud cases right |
| 65 | A readable name and one sentence for every suspect, on the page, in the console and in the JSON. The page says how a foreign file was read | `report/`, `agent/court.py`, `web/js/suspects.js` | `test_approval_page`, `test_web` |
| 66 | Notes for the stage left the public documents; claims about proof and read-only access say what is really checked | `docs/`, `scripts/dossier_page.html` | read again |
| 67 | A first list of 16 concepts for matching a change and an error by meaning gained four and lost three of 36 development incidents. It was thrown away; row 71 is what replaced it | not in the code | measured on a development seed |
| 68 | One unreadable value costs that value and not the investigation. What is left out is reported | `secant_court/clean.py`, `bundle.py` | 400 incidents with randomly damaged values: 92 stopped the engine before, none now; 31 are refused in one line because the alert itself can't be read |
| 69 | Events that carry their content in an envelope (CloudEvents, message queues) are opened | `ingest/anything/sources.py` | `test_any_bundle` |
| 70 | dbt files, GitHub's commit list, PagerDuty alerts and Elastic logs are read. `raw.orders` and `mart.orders` stay two tables, and BigQuery's backticks are understood | `ingest/anything/` | `test_names_and_queries`; the reader as it was got 5 of 148 such bundles right: [benchmarks.md](benchmarks.md#the-same-incidents-in-other-formats) |
| 71 | When much of a foreign bundle can't be read, or a suspect's output was never measured, the answer stays a lead | `agent/court.py` | `test_an_answer_from_a_half_read_bundle_stays_a_lead`, `test_a_suspect_that_nobody_measured_keeps_the_answer_open` |
| 72 | A note with a timeline and quoted logs, a queue whose reader is broken, row counts inside run records, and services that only an error names are understood | `ingest/anything/` | `test_handwritten_incidents` |
| 73 | *What changed after the last healthy run?* When nothing settles a failure, the changes made since then come first, and those about the part that failed before the others. Such an answer always stays LOW | `secant_court/explain.py`, `concerns.py`, `config/concerns.yaml` | `test_since_healthy`; [benchmarks.md](benchmarks.md#when-change-and-error-share-no-word) |
| 74 | Without a ledger, a change whose undo moves a number known to be wrong comes before its neighbours. Among several, the one that promised to change nothing comes first and the one that announced new numbers last | `secant_court/decide.py`, `config/notices.yaml` | `test_the_change_that_moved_a_number_known_to_be_wrong_...` |
| 75 | Without a ledger an alert is dismissed only after every new change was tried on the copy. A quiet alert with nothing behind it is closed as "No fault found, not proven", and a new change that couldn't be tried is named | `secant_court/observe.py`, `report/`, `web/js/` | `test_no_ledger` |
| 76 | 72 incidents in the words of a local language model; half of the texts were never read by us | `bench/reword.py`, `bench/scenarios/wordings_by_model.json` | group *reworded by model* in [benchmarks.md](benchmarks.md#by-group) |
| 77 | A service is found by its measurements in two steps: the largest lasting rise, then the node that explains it, either busy itself or normally faster and clearly slowed. Errors that come out of nothing no longer decide | `secant_court/telemetry.py`, `where.py`, `trial.py` | `test_telemetry`; 122 of the 125 public failures it was developed on, 215 of 250 blind: [benchmarks.md](benchmarks.md#the-blind-test) |
| 78 | A few repeated rows are a sign in a table that never had any | `secant_court/oddrows.py` | `test_a_few_repeated_rows_...`; measured again on a new seed, [benchmarks.md](benchmarks.md) |
| 79 | The faulty service is told from those that wait for it by the largest rise as a ratio, for typical and for the slowest requests. An idle service that wakes up no longer counts, and the last step is taken only to a service whose answers get lost on the way | `secant_court/telemetry.py` | `test_the_node_that_holds_the_fault_is_told_from_those_that_suffer`; 362 of 375 public failures, and 86 of 90 blind: [benchmarks.md](benchmarks.md#data-we-didnt-make) |
| 80 | BARO, the scorer we compare with, gets memory in megabytes, as in its authors' code. In bytes it had come out too low | `bench/rcaeval.py` | its Avg@5 equals the ten values its authors list; `test_the_baseline_gets_what_its_authors_feed_it` |
| 81 | **Command center**: a new console in React and TypeScript with a War Room, causal graph, evidence explorer, replay lab, remediation, approvals and benchmark lab. The API gained a list of runs and the measured results | `frontend/`, `web/`, `service/app.py`, `bench/publish.py` | `test_web`, `test_service`, `frontend/e2e/walk.ts` |
| 82 | **A learned order of services.** Where a service clearly fails more than usual, 16 readable signs with learned weights put the services in order. Without failures the rule of rows 77 and 79 stands unchanged | `secant_court/signs.py`, `signs.json`, `telemetry.py`, `SECANT_RESEARCH/benchmarking/train_ranker.py` | `test_telemetry`; [benchmarks.md](benchmarks.md#the-learned-order-of-services) |
| 83 | **Research collection:** published incidents read from their official pages, a small shop in which the same mechanisms really happen, variations of its recordings, and the scores on all of them | `SECANT_RESEARCH/` | its own `validate.py`, `test_research` |
| 84 | **The order of services learns from more kinds of evidence.** 53 signs now, from readings, log lines and recorded requests. The weights come from public failures, the test shop and 548 small systems drawn at random. Where two services fit equally well, both are named | `secant_court/signs.py`, `said.py`, `paths.py`, `SECANT_RESEARCH/benchmarking/train_ranker.py` | `test_telemetry`, `test_said`, `test_paths`; [benchmarks.md](benchmarks.md#the-learned-order-of-services) |
| 85 | Lines that say a service was stopped, killed or started count for that service, also when systemd, Podman, Docker, Kubernetes, Pacemaker or HAProxy wrote them | `secant_court/stops.py` | `test_stops` |
| 86 | The callers of a service are held against each other: one that alone is refused or no longer gets through is the suspect, not the service it calls | `secant_court/paths.py` | `test_paths` |
| 87 | **Faults that move no reading far.** Eleven quiet signs: more questions in one request, more lines written, memory never given back, requests that stand still again and again, answers that make the askers fail. What another service explains doesn't count, and a quiet sign never adds to certainty | `secant_court/signs.py`, `paths.py`, `said.py`, `telemetry.py`, `SECANT_RESEARCH/benchmarking/train_quiet_signs.py` | `test_quiet_faults`; [eighth_test.md](../SECANT_RESEARCH/reports/eighth_test.md) |
| 88 | **A moment for them without an alert.** Where no reading leaves its usual range, the same signs are looked for at several moments, and one that lasts gives the time of the fault | `secant_court/detect.py`, `ingest/anything/assemble.py` | `test_quiet_faults` |

## Removed or moved

| What | Where it went | Why |
|---|---|---|
| `p2/`, `schemas/p2.py`, `tests/p2/` | its metric contract lives on in `secant_court/contract.py`, its worked example in `tests/test_repair_engine.py` | second copy of replay and share split |
| `secant_court/playbooks/` | merged into `playbooks/` | two sets of the same classes |
| `secant_court/gate.py`, `render.py`, `prompts/`, `prompts/observe_v1.md` | gone | unused or duplicated |
| `secant_court/forge.py`, `outages.py`, `redteam.py`, `bench.py`, `mix.py` | `bench/` | test data and scoring are not part of the engine |
| `secant_court/calibrate.py`, `calibration.json` | `secant_court/belief.py` | said 90% where 71% was right |
| `bench/synthetic.py`, `random_mix.py`, `baselines.py`, `ai_value.py` | `bench/suite.py`, `bench/models.py` | four scripts with four ways of scoring |
| `secant_court/gitread.py` | `ingest/git_history.py` | nothing used it, and it could not run on Windows |
| the old report template | `report/templates/` rewritten | it showed codes and raw records, and said less than the package knew |
| the dossier of 23 December, the old design PDF and other documents of the first version | `archive/old_docs/` | they describe the first version and its numbers |

Everything removed is still in `archive/original_2026-12-24.zip`, on the team's machine. The archive isn't in Git.

## Bugs found and fixed

D1 to D12 are described in the [audit](01_project_intelligence_report.md). Found later, while building:

| Bug | Fix |
|---|---|
| Yesterday was rebuilt with an edit made only that evening | The edit's time is compared with that day's run, not with the date |
| A repair built on an estimate was labelled VERIFIED | Only an exact repair can be VERIFIED |
| A nearby change without a mechanism settled at MEDIUM | It stays LOW |
| A recovered alert was called a false alarm, HIGH severity and suspect at the same time | One answer: false alarm, INFO, no suspect |
| Taking one edit out of a stack put a line inside a colleague's later edit | Whole lines first, then words, and both neighbours must agree |
| **My own edit dropped the rule that a model's reading alone never settles a case** | Rule restored; a test now fails without it |
| Changes that had been live for days without harm kept confidence down | Several days on which the report was right speak against them |
| A build that runs but gives no row counted as "cannot be repeated" | An empty day on the copy and in the report is a match |
| Fresh seed: a table was blamed although it only inherited its input's loss | If the step between kept its usual share of rows, the loss came in with the input (719 of 720 new incidents right) |
| **My benchmark scored the Court, not the package a person reads.** The agent around it threw away right answers when an alert looked recovered | `score --final` scores the final package; the agent's override is narrowed |
| A planted instruction still reached claims and the plan | Text that looks like an instruction is withheld everywhere, not only in the summary |
| The test for leaked secrets proved nothing: its incident did not exist | Rewritten; the builder now refuses unknown names |
| With two causes, the headline and the plan named one | One list of causes, used everywhere |
| After the fix, a day without a ledger was compared with the median of other days | It is compared with the number the copy gave |
| The page said "undoing commit X" when the copy had only removed duplicates | The sentence is built from what the copy did |
| 35 of 166 named causes had no claim | Every named cause has one |
| The rebuild list left out affected jobs, the blast radius covered one cause only | Both follow every cause |
| **Without a ledger, a second run that still carried the fault was dismissed as "recovered by itself", at MEDIUM.** Found by a test written to break the new rule | Nothing is dismissed before every new change was tried on the copy, and the copy is held against the number shown now, not against the one in the old alert |
| The first look "verified" empty answers | No finding, no claim |
| The demo case "crash" did not crash | It does now; the old one is called "renamed" |
| **My own new unit repair guessed kilometres for miles and cleared the guilty change** | Every quartile must move like the average; kinds stored as numbers are read as kinds |
| A lead reached MEDIUM because its undo moved the number, even in the wrong direction | No mechanism, no MEDIUM |
| Seed 108, 776 new incidents: five settled answers were wrong | Five rules, not five exceptions: rows 38 to 40, "a table inside its usual range does not clear its writer", "nobody is blamed for what was probably damaged upstream". Same set afterwards: none wrong |
| One bad day in the ledger's history widened the accepted range for three months | Days that were wrong themselves are left out |
| Refusing an edited package, or a file that isn't one, ended in a Python traceback on the command line. Found by trying every attack of the demo script | One clear line, exit code 2 |
| Money columns of type DECIMAL stopped the investigation. Real warehouses use them everywhere; our own incidents never did | Totals are read as plain numbers; `test_decimal_columns_and_small_reference_tables_survive` |
| A small reference table with an old date in it was copied with 60 days only, so a join lost rows and the replay failed | Tables up to 100,000 rows are copied whole |
| **Without a ledger, a report with several rows a day stopped the engine or was held against a single row instead of the day's total.** Found by writing the incidents in a new format | Day totals are compared with day totals; the formula no longer overflows. `test_a_report_with_many_rows_a_day_is_held_against_its_usual_total` |
| Times with a zone were counted on the local day of the computer, so the same file could give another answer in another country | Everything is read in UTC; `test_times_with_a_zone_mean_the_same_everywhere` |
| **A report whose own table lies in the bundle was suspected of having damaged itself.** Found with a hand-written BigQuery case; no incident of the benchmark has this shape | The report is its own step above that table. `test_two_schemas_with_the_same_table_name_are_kept_apart_up_to_the_verdict` |
| The scoring didn't count a confident cause for a harmless incident as settled and wrong | It does, for both versions |
| Reading an incident twice into the same folder ended in a traceback | The folder is written anew if Secant made it, and refused in one line if not |
| A package from a foreign file couldn't be approved, because its form didn't know the new part | The form knows it; `test_a_person_can_see_how_a_foreign_file_was_read_and_decide` |
| **Found by my own speed test, after the measurement:** above about 65 tables an investigation had used up its questions before the deciding test | The limit grows with the tables. Everything was measured again: row 55 |

## Decisions

| Decision | Reason |
|---|---|
| Level 1 returns `remediation_recommendation: null`; Level 2 fills it | Project rule 7. The old code broke it. |
| The frozen 326 incidents are never regenerated | They were built by the original generators, so before and after are comparable. |
| No outside dataset is downloaded without approval | File, source and size are listed for a yes or no. |
| One test expectation was changed | The engine now repairs a two-fault case completely that the old test expected to stay partly unexplained; the new test is stricter |
| No sentence-embedding model for linking changes to errors | Tried two: 59% and 67% of pairs right where chance gives 25%. A wrong link costs more than a missing one |
| The console is built once and its files are kept in `web/`; it loads nothing from outside | Running Secant needs only Python, a strict content policy is possible, and it works in a closed network |
| An older release that ran fine since stays "could not be settled" beside the change that triggered it | The records cannot show a dormant fault; the page says so |

## Known weaknesses, left as measured

The rules were fixed before the first look at the final incidents. These were found by looking, so they are written down and not repaired. A repair needs a new seed.

- **A silent loss can be placed one step too far down.** That is the one settled answer of 663 that was wrong, and only with a ledger. A load had skipped records without an error. The drop stood out only one table further down, and the job that writes that table got the blame at MEDIUM.
- **An unusual value upstream can take the blame for a failure further down.** That was the one wrong settled answer with each of the seeds 20261224, 20270101 and 20270102. The rule is unchanged.
- **Change and error in unrelated words, with nothing to replay.** Of 36 wordings that nobody had read, 17 led to the cause. The others end as a wrong or missing lead, always at LOW.
- **Without a ledger a decision and a fault look alike.** An innocent change comes first, or is called a cause, in 11 of 663 incidents, 10 times at LOW.

## Not verified

| What | Why |
|---|---|
| Any outside incident with queries to replay | None was found in public. RCAEval has none; its 735 failures were all scored |
| A whole investigation inside the container, and the compose file | GitHub's pipeline builds the image, starts it read-only as an ordinary user and gets an answer from it. More was not tried |
| Fresh installation from the internet | The setup script was run with the packages already present, see [testing.md](testing.md) |
| macOS | Built and tested on Windows 11; GitHub's pipeline runs every test on Linux |
| Larger language models | Only local ones with 3 and 7 billion parameters were tried |
| Snowflake, BigQuery and other warehouses | Secant reads DuckDB |
| Several people working in the console at the same time | Not tried |
