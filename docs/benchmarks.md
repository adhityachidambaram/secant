# Benchmarks

## What was fixed before the first look

- **Seed 20270227**, never used before, built on 27 December 2026 at 00:49 with engine `51c8cea12a8ab8c9`, frozen before. Three incidents per failure family, all groups of `bench/suite.py`. The 72 incidents of the group *reworded by model* have the same texts in every seed.
- **Seed 28948203** is the next first look. It was drawn at random and written down here on 28 December 2026, before any incident was built from it, for engine `a90b10707bf748df`. Three incidents per failure family, scored once with the ledger and once without. Whatever comes out is published.
- **The engine has changed since the first look at 20270227.** Its incidents were built and run again on 28 December 2026 with the engine named below. With the ledger the answers to two incidents changed, without it those to 12. For this engine that seed is a repetition and not a first look.
- **Both versions read the same incidents.** The first version is the untouched code from `archive/original_2026-12-24.zip`, scored on 27 December. The code that builds the incidents hasn't changed since. Built with the code of both days, all files hold the same; of the 663 databases, 120 were compared. What is scored is the approval package a person reads, not an inner result.
- **Twice:** with the independent ledger, and with every trace of it removed.
- **Right** means: the named cause is the one that was planted, or the package says false alarm when nothing was planted.
- **Settled** means the package says MEDIUM or HIGH. *Settled and wrong* is the number that matters most, because a person acts on it. A confident cause for an incident where nothing was planted counts as settled and wrong too.
- **Innocent change blamed** counts a harmless change that comes first or is called a cause, at any confidence.
- **Comparison:** exact McNemar test on the same incidents, and an interval that resamples whole failure families, because incidents of one family are alike.
- **No tuning after the first look.** No rule, weight or threshold may change because of an incident here. If something is wrong, it is reported as wrong.

**Two earlier starts of seed 20270101 gave no number.** They were stopped after a few minutes, because our own tests had found three faults in the new rules: a change blamed only because it quoted the error, a dismissal that said more than was checked, and one that called a second faulty run "corrected". All were repaired, the rules were frozen, and only then were its first scores seen.

**Earlier measurements,** each on its own unused seed with the same plan:

| Seed | Incidents | Right with a ledger | Right without | Settled and wrong, with and without | What changed afterwards |
|---|---|---|---|---|---|
| 20261224 | 591 | 555 (93.9%) | not kept | 1 and 1 | Any format is read, Google Cloud, limits and quotas as class 7 |
| 20261230 | 591 | 555 (93.9%) | 495 (83.8%) | 0 and 3 | *What changed after the last healthy run?*, a vocabulary of platform parts, and what may be said without a ledger |
| 20270101 | 663 | 615 (92.8%) | 595 (89.7%) | 1 and 1 | How a service is found by its measurements, and a few repeated rows as a sign |
| 20270102 | 663 | 614 (92.6%) | 596 (89.9%) | 1 and 1 | How the faulty service is told from those that wait for it |
| 20270103 | 663 | 617 (93.1%) | 597 (90.0%) | 1 and 0 | Which words may link a change to an error, answers of a person about the map, and the learned order of services |
| 20270227 | 663 | 618 (93.2%) | 600 (90.5%) | 1 and 1 | More formats, the start of an incident without an alert, and more care before a day is called healthy |

The tables are written by `python -m bench.publish tables` from `docs/results/*.json`. No number in them is typed by hand.

## The newest first look

These are the first rows of the results in the [README](../README.md#results). Only the present version was scored, once with the ledger and once without. What this seed showed has changed no rule.

<!-- table fresh_engine -->

Seed 28948203, 663 incidents. Engine `a90b10707bf748df`, Python 3.13.18, DuckDB 1.5.6. The same mark stands in every approval package (`court.run.code_config_sha256`), so it can be seen which engine wrote it.

<!-- end -->

<!-- table fresh -->

| Run | Incidents | Right (95% interval) | Settled and right | Settled and wrong | Innocent change blamed | True cause cleared | Both causes named | Crashes | Secrets shown |
|---|---|---|---|---|---|---|---|---|---|
| With the ledger | 663 | 613 (92.5%, 90 to 94) | 411 | 0 | 2 | 0 | 39/45 | 0 | 0 |
| Without a ledger | 663 | 582 (87.8%, 85 to 90) | 270 | 0 | 10 | 1 | 28/45 | 0 | 0 |

<!-- end -->

<!-- table fresh_groups -->

| Group | Incidents | Right | Settled | Settled and wrong | Right without a ledger | Settled and wrong without a ledger |
|---|---|---|---|---|---|---|
| classes | 54 | 54 | 47 | 0 | 53 | 0 |
| two faults | 18 | 18 | 17 | 0 | 18 | 0 |
| outage shapes | 195 | 193 | 146 | 0 | 188 | 0 |
| outages | 54 | 53 | 52 | 0 | 51 | 0 |
| reworded | 36 | 30 | 0 | 0 | 30 | 0 |
| legitimate changes | 54 | 54 | 39 | 0 | 46 | 0 |
| hostile | 60 | 60 | 35 | 0 | 57 | 0 |
| unseen class | 6 | 6 | 0 | 0 | 6 | 0 |
| false alarms | 12 | 12 | 0 | 0 | 12 | 0 |
| weak evidence | 15 | 6 | 0 | 0 | 6 | 0 |
| real project | 63 | 63 | 51 | 0 | 51 | 0 |
| one kind of row | 24 | 24 | 24 | 0 | 24 | 0 |
| reworded by model | 72 | 40 | 0 | 0 | 40 | 0 |

<!-- end -->

Every wrong settled answer of this look:

<!-- table fresh_wrong -->

None.

<!-- end -->

- **It is a little lower than the look before it:** 613 instead of 618 with the ledger, 582 instead of 600 without. The two seeds are different incidents, so part of that is chance. The older seed, run again, shows the part that isn't: 617 instead of 618, and 589 instead of 600.
- **What the engine lost without a ledger is mostly healthy days.** On the older seed, 9 of the 11 are days of the *real project* on which nothing was wrong. The engine used to call them false alarms. Now it says that it can't tell without an independent number.
- **All 10 innocent changes that come first without a ledger, and both with it, stand at LOW.**

The groups are explained [further down](#by-group).

## The older seed, run again

Everything from here to [the chances](#does-a-stated-chance-hold) compares the first version with the present one on seed 20270227. For the present engine this is a repetition and not a first look.

<!-- table engine -->

Seed 20270227, 663 incidents. Engine `a90b10707bf748df`, Python 3.13.18, DuckDB 1.5.6. The same mark stands in every approval package (`court.run.code_config_sha256`), so it can be seen which engine wrote it.

<!-- end -->

## Before and now, with a ledger

<!-- table with_ledger -->

| Version | Incidents | Right (95% interval) | Settled and right | Settled and wrong | Innocent change blamed | True cause cleared | Both causes named | Crashes | Secrets shown |
|---|---|---|---|---|---|---|---|---|---|
| First version | 663 | 499 (75.3%, 72 to 78) | 314 | 36 | 46 | 31 | 27/45 | 0 | 0 |
| Now | 663 | 617 (93.1%, 91 to 95) | 416 | 0 | 3 | 0 | 39/45 | 0 | 0 |

<!-- end -->

### Where the difference comes from

<!-- table origin -->

| Kinds of incident | Incidents | First version right | Now right | First version settled and wrong | Now settled and wrong |
|---|---|---|---|---|---|
| Those the first version was built with | 450 | 412 | 435 | 1 | 0 |
| Added after its audit: legitimate changes, real project, one kind of row, reworded by model | 213 | 87 | 182 | 35 | 0 |

<!-- end -->

- On the kinds of incident the first version was built with, both do nearly equally well. What is gained there is the group *reworded*, whose texts we knew. Part of the total therefore depends on how many incidents of each kind are in the set.
- The real gain is in three kinds that were written after the audit had found the flaw: an honest change on the same day, a real project, damage to one kind of row.

## Before and now, without a ledger

<!-- table without_ledger -->

| Version | Incidents | Right (95% interval) | Settled and right | Settled and wrong | Innocent change blamed | True cause cleared | Both causes named | Crashes | Secrets shown |
|---|---|---|---|---|---|---|---|---|---|
| First version | 663 | 463 (69.8%, 66 to 73) | 314 | 44 | 47 | 31 | 27/45 | 0 | 0 |
| Now | 663 | 589 (88.8%, 86 to 91) | 268 | 1 | 9 | 1 | 27/45 | 0 | 0 |

<!-- end -->

Without a ledger nothing says which of two numbers is the right one. So fewer answers are settled, and more end as a list of names with a question for the owner.

<!-- table moves -->

- **Settled and wrong:** 44 answers of the first version, 1 now. In 36 of the 44 something was planted, and the present version names it in 34, 23 times at LOW.
- **An innocent change comes first, or is called a cause,** in 9 incidents, 9 times at LOW.
- **Named by the first version only:** 12 incidents, 12 of them now at LOW.

<!-- end -->

## Is the difference real?

Same incidents, both versions. *Only the first* counts incidents where the first version did well and the present one didn't.

<!-- table paired -->

| Ledger | Question | First version | Now | Only the first | Only now | Difference in points (95%, by family) | p (exact McNemar) |
|---|---|---|---|---|---|---|---|
| yes | Named the cause | 499 | 617 | 6 | 124 | +17.8 (+11.7 to +24.4) | below 0.000001 |
| yes | Was not sure and wrong | 627 | 663 | 0 | 36 | +5.4 (+2.0 to +10.2) | below 0.000001 |
| yes | Blamed no innocent change | 617 | 660 | 3 | 46 | +6.5 (+2.7 to +11.7) | below 0.000001 |
| no | Named the cause | 463 | 589 | 12 | 138 | +19.0 (+13.1 to +25.3) | below 0.000001 |
| no | Was not sure and wrong | 619 | 662 | 0 | 43 | +6.5 (+2.8 to +11.4) | below 0.000001 |
| no | Blamed no innocent change | 616 | 654 | 5 | 43 | +5.7 (+2.1 to +10.7) | below 0.000001 |

<!-- end -->

<!-- table held -->

All of the 6 differences hold when whole failure families are resampled.

<!-- end -->

## Every wrong settled answer

<!-- table wrong -->

| Ledger | Incident | Kind | Named | Right would be | Confidence |
|---|---|---|---|---|---|
| no | 0105 | mandrill wrap | job:harbor_orbit_79 | job:relay_nimbus_66 | MEDIUM |

<!-- end -->

It is one incident, and only without a ledger. At the first look at this seed it was wrong with the ledger too; there the engine now names another wrong lead, at LOW. A database stopped taking writes, and the job that needed it failed. One of the tables that job reads was slightly unusual that day, and the job that writes it got the blame at MEDIUM. The measurements with seeds 20261224, 20270101 and 20270102 had one wrong settled answer each of the same kind. With seed 20270103 it was another one: a load had skipped records without an error, and the drop stood out only one table further down. The rules behind both were left alone, because these cases were found by looking at the final incidents, so they can happen again.

**No real incident was dismissed as a false alarm,** with a ledger or without.

## By group

<!-- table groups -->

| Group | Incidents | First version right | Now right | Now settled | Now settled and wrong | Now right without a ledger |
|---|---|---|---|---|---|---|
| classes | 54 | 54 | 54 | 48 | 0 | 53 |
| two faults | 18 | 18 | 18 | 18 | 0 | 18 |
| outage shapes | 195 | 194 | 192 | 145 | 0 | 189 |
| outages | 54 | 52 | 54 | 54 | 0 | 52 |
| reworded | 36 | 10 | 33 | 0 | 0 | 33 |
| legitimate changes | 54 | 22 | 54 | 39 | 0 | 47 |
| hostile | 60 | 60 | 60 | 37 | 0 | 57 |
| unseen class | 6 | 6 | 6 | 0 | 0 | 6 |
| false alarms | 12 | 12 | 12 | 0 | 0 | 12 |
| weak evidence | 15 | 6 | 6 | 0 | 0 | 6 |
| real project | 63 | 33 | 63 | 51 | 0 | 51 |
| one kind of row | 24 | 12 | 24 | 24 | 0 | 24 |
| reworded by model | 72 | 20 | 41 | 0 | 0 | 41 |

<!-- end -->

| Group | What is in it |
|---|---|
| classes | The nine failure classes of the brief, half of them hard |
| two faults | Two causes on one day |
| outage shapes | 65 shapes of real outages |
| outages | 18 public outages, rebuilt |
| reworded | The same outages; change and error share no words. We knew these texts when the rule for them was written |
| legitimate changes | An innocent change moves the number too |
| hostile | 20 attacks: planted orders, damaged files, secrets, huge logs |
| unseen class | A failure no playbook knows |
| false alarms | Nothing is wrong |
| reworded by model | Six more descriptions of 12 outages, written by a local model; see [below](#when-change-and-error-share-no-word) |
| weak evidence | Whole sources are missing. The honest answer is "not settled" |
| real project | A company with Git, warehouse, runs, logs and ledger, read by `ingest/` |
| one kind of row | A load damages only one kind of row |

## What each test carries

One test is switched off, everything else stays. Counted on the engine itself, with a ledger. This table comes from the earlier run; the line above it names the seed and the engine.

<!-- table switched_off -->

Seed 20261224. Engine `2c070a0f6c9920e7`.

| Switched off | Right | Against the whole | Settled and wrong | Innocent change blamed | True cause cleared |
|---|---|---|---|---|---|
| Nothing | 555 |  | 1 | 0 | 0 |
| T1: Before the alert? | 543 | -2.0 points, p 0.000488 | 13 | 3 | 0 |
| T2: On the path to the report? | 555 | +0.0 points, p 1.00 | 1 | 0 | 0 |
| T3: Is its output unusual? | 525 | -5.1 points, p below 0.000001 | 23 | 5 | 0 |
| T4: Do all users of a shared thing fail? | 552 | -0.5 points, p 0.25 | 4 | 0 | 0 |
| T5: Undo it on the copy | 499 | -9.5 points, p below 0.000001 | 37 | 17 | 28 |
| T7: Was the input already bad? | 516 | -6.6 points, p below 0.000001 | 3 | 27 | 0 |
| T8: Did the fault enter there? | 555 | +0.0 points, p 1.00 | 1 | 0 | 0 |
| LINK: Does it name what the error names? | 426 | -21.8 points, p below 0.000001 | 129 | 0 | 9 |
| SETS: Search for causes that act together | 523 | -5.4 points, p below 0.000001 | 27 | 52 | 0 |
| Every test: the nearest failing job or change | 329 | -38.2 points, p below 0.000001 | 262 | 371 | 0 |

<!-- end -->

- **LINK carries the most.** Without it, 129 answers are settled and wrong: a failed job gets blamed for an error that names something else.
- **T5 is what makes two causes findable** (39 of 45 with it, 6 without), and without it 28 true causes are cleared.
- **SETS and T7 protect the innocent.** Without them 52 and 27 harmless changes are blamed.
- **T2 changes nothing in this set, T8 only settles three more answers, and T4 matters in three incidents.** T2 costs nothing and rules out what can't reach the report, so it stays. That is an argument, not a measurement.
- **With no test at all,** naming the nearest failing job or change is right in 329 of 591.

## Does a stated chance hold?

Each package says how likely its answer is. A score of 0 is perfect, and always saying 50% gives 0.25.

<!-- table stated -->

| Ledger | Version | Answers | n | Stated chance | Right | Brier score |
|---|---|---|---|---|---|---|
| yes | First version | all answers with a name | 629 | 93.7% | 74.1% | 0.218 |
| yes | First version | settled | 350 | 96.5% | 89.7% | 0.093 |
| yes | First version | not settled | 279 | 90.2% | 54.5% | 0.375 |
| yes | Now | all answers with a name | 627 | 85.1% | 92.7% | 0.088 |
| yes | Now | settled | 416 | 97.8% | 100.0% | 0.002 |
| yes | Now | not settled | 211 | 60.0% | 78.2% | 0.258 |
| no | First version | all answers with a name | 661 | 93.6% | 70.0% | 0.251 |
| no | First version | settled | 358 | 96.5% | 87.7% | 0.110 |
| no | First version | not settled | 303 | 90.1% | 49.2% | 0.418 |
| no | Now | all answers with a name | 638 | 79.5% | 90.0% | 0.125 |
| no | Now | settled | 269 | 98.2% | 99.6% | 0.005 |
| no | Now | not settled | 369 | 66.0% | 82.9% | 0.212 |

<!-- end -->

The present chances come from 30 weights, learned from incidents of other seeds. Here they are fitted again from those seeds and tried on incidents of a seed that was new then. Whole failure families were kept out of the learning. This table and the next one come from an earlier run; the chances themselves haven't changed since.

<!-- table chances -->

| Incidents | Answers | n | Stated chance | Right | Brier score | Calibration error |
|---|---|---|---|---|---|---|
| Training families, each judged unseen | all answers | 563 | 91.9% | 92.5% | 0.0461 | 0.0668 |
| Training families, each judged unseen | settled | 386 | 98.4% | 100.0% | 0.0009 | 0.0157 |
| Training families, each judged unseen | not settled | 177 | 77.5% | 76.3% | 0.1446 | 0.1992 |
| New seed, families never trained on | all answers | 99 | 90.9% | 88.9% | 0.0428 | 0.0745 |
| New seed, families never trained on | settled | 80 | 97.6% | 100.0% | 0.0016 | 0.0236 |
| New seed, families never trained on | not settled | 19 | 62.7% | 42.1% | 0.2163 | 0.2889 |
| New seed, known families | all answers | 456 | 92.2% | 94.5% | 0.0279 | 0.0518 |
| New seed, known families | settled | 331 | 97.6% | 99.7% | 0.0046 | 0.0205 |
| New seed, known families | not settled | 125 | 77.8% | 80.8% | 0.0898 | 0.1347 |

<!-- end -->

- **Settled answers are right more often than they say.** Unsettled ones on families the learning never saw are right *less* often than they say, and there are only 19 of them.
- **The weights in use are a little older.** Fitted again, five of the 30 move, by 0.016 at most. 696 of the 717 training incidents give exactly the same numbers again. The other 21 come from the demo company, which got one more case after the fit.

When the cause isn't settled, the package gives a list of names. It aims to hold a true cause nine times out of ten.

<!-- table lists -->

| Incidents | Unsettled answers | The list holds a true cause (95%) | Names on the list | The first name is right |
|---|---|---|---|---|
| New seed, as shown in the packages | 144 | 94% (88 to 97) | 2.47 | 76% |
| Training families, each judged unseen | 177 | 92% (87 to 95) | 2.82 | 76% |
| New seed, families never trained on | 19 | 100% (83 to 100) | 6.42 | 42% |
| New seed, known families | 125 | 93% (87 to 96) | 2.52 | 81% |

<!-- end -->

## The same incidents in other formats

Judges and other teams won't use our evidence folder. So a quarter of the incidents was written out in six other formats and read back by `ingest/anything/`. The answers should stay the same.

<!-- table formats -->

Every 4th incident of seed 20270227. Engine `a90b10707bf748df`.

| The same incidents as | Read | Right | Settled, right | Settled, wrong |
|---|---|---|---|---|
| Our own evidence folder | 166 of 166 | 155 | 106 | 0 |
| One JSON file from a ticket tool | 166 of 166 | 154 | 90 | 0 |
| A tree by service, times as seconds since 1970 | 166 of 166 | 155 | 90 | 0 |
| A folder of CSV files | 166 of 166 | 155 | 90 | 0 |
| Notes, log files and the output of `git log` | 166 of 166 | 151 | 85 | 0 |
| A stream of CloudEvents | 166 of 166 | 155 | 90 | 0 |
| dbt files, GitHub's commit list, a PagerDuty alert, Elastic logs | 166 of 166 | 147 | 67 | 0 |

<!-- end -->

- **No settled answer was wrong** in any of the seven formats.
- **One incident is no longer a test here.** Incident 0432 as CloudEvents is a file of 54 MB, which the first look refused as too large. Files of that size are now read line by line and thinned. The first way of thinning lost the alert and one of two changes in this very incident, so it was corrected: what is rare in a file is now kept whole.
- **What the formats have in common with ours:** the facts. Names of files and fields, the nesting, the way times are written and how a dependency is said are different in each.
- **The first look at the last format was bad, and that is the honest number for a format nobody prepared for.** It was written when the reader was thought to be finished. That reader got 5 of 148 right, and 5 answers were settled and wrong ([the file](results/other_formats_first_look.json) counts 2 right, because it compares names more strictly). It didn't know dbt's qualified table names, took a GitHub commit apart into two records, and lost settings that stand in a group of their own.
- **What changed after it:** those faults were corrected, so the table above is no longer a test on something unseen. Two rules were added for formats that still surprise us. When more than a quarter of the records can't be read, or a suspect's output was never measured, an answer stays LOW unless a replay proves it.
- **What caution costs:** the second rule only applies to foreign formats. That is why fewer right answers are settled there, although the cause named is nearly always the same.
- **Five incidents typed by hand** (`tests/handwritten/`) are a small check without our generators: JSON files, loose files from four tools, spreadsheets with a Git log, and a note. The right cause comes first in all five, at LOW, because none holds data to replay. The reader was improved with them in view.
- **What it doesn't show:** all of this was written by us. A stranger's file will hold more surprises. Secant then says what it didn't understand.

## Google Cloud

Eight faults, written as Google Cloud exports them: Cloud Logging, audit logs, BigQuery jobs, Airflow task instances from Composer, a Cloud Monitoring incident, Service Health. Each incident also has harmless changes on the same day.

<!-- table google -->

Seed 20270227. Engine `a90b10707bf748df`.

| Fault | Incidents | Right | Settled, wrong |
|---|---|---|---|
| A role taken from the service account | 5 | 5 | 0 |
| A role replaced by one that can't read data | 5 | 5 | 0 |
| BigQuery: quota for concurrent queries exceeded | 5 | 5 | 0 |
| BigQuery: too many table updates | 5 | 5 | 0 |
| Composer: worker out of memory after its size was cut | 5 | 5 | 0 |
| Composer: a pinned package breaks an import | 5 | 5 | 0 |
| Region outage, on the provider's status page | 5 | 5 | 0 |
| Region outage, not announced | 5 | 5 | 0 |
| Together | 40 | 40 | 0 |

<!-- end -->

- **Every answer is LOW.** These exports hold no measurements and no ledger, so nothing can be replayed. The cause comes first, with its evidence, and the page says what would settle it.
- **Eight faults are not many,** and we built them ourselves in Google's formats. No export of a real account was tried.

## Data we didn't make

RCAEval (Pham et al., WWW 2025) holds failures that others injected into running microservices: [Zenodo 14590730](https://zenodo.org/records/14590730), CC BY 4.0. We use its first part, RE1: three systems with 125 failures each. In every system five services got five kinds of fault, five times each. From the second part, RE2, we use the 90 failures in Sock Shop, for a blind test.

<!-- table outside -->

| System | Failures | Guessing, first | BARO, first | Secant, first | BARO, first three | Secant, first three |
|---|---|---|---|---|---|---|
| Online Boutique | 125 | 7.5% | 92 (73.6%) | 121 (96.8%) | 116 (92.8%) | 125 (100.0%) |
| Sock Shop | 125 | 6.7% | 106 (84.8%) | 121 (96.8%) | 124 (99.2%) | 124 (99.2%) |
| Train Ticket | 125 | 1.6% | 70 (56.0%) | 120 (96.0%) | 101 (80.8%) | 123 (98.4%) |
| Together | 375 | 5.2% | 268 (71.5%) | 362 (96.5%) | 341 (90.9%) | 372 (99.2%) |

<!-- end -->

<!-- table outside_faults -->

| What was injected | BARO, first | Secant, first | BARO, first three | Secant, first three |
|---|---|---|---|---|
| Processor | 83% | 100% | 97% | 100% |
| Memory | 91% | 100% | 97% | 100% |
| Disk | 75% | 100% | 97% | 100% |
| Network delay | 61% | 96% | 88% | 99% |
| Packet loss | 48% | 87% | 75% | 97% |

<!-- end -->

- **What is measured:** `secant_court/telemetry.py`, which says where a fault sits. These failures have no queries, no ledger and no history of changes, so nothing is replayed. Every method is told when the failure began.
- **How the place is found:** every reading is compared with its own usual level. The same delay is a smaller part of a longer wait, so whoever only waits rises by less, and the search begins at the largest lasting rise as a ratio. A service whose own processor, memory or disk rose at least half as much, counted in logarithms, explains it, unless that rise is next to nothing beside what another service gained.
- **One step further on** stands a service whose answers get lost on the way. It has sent them already, so it hardly looks slower: its typical and its slowest requests both take clearly longer, and still less than the leading service needs on a good day.
- **The rule was developed on these 375 failures,** so the two tables above are no blind test. Two of those come next.
- **BARO is our copy of the published rule,** and gets its data as its authors' code prepares it: ten minutes on either side, no median latencies, memory in megabytes. With that it reaches the Avg@5 its authors list for every fault in Sock Shop and Train Ticket ([their change log](https://github.com/phamquiluan/RCAEval/blob/main/CHANGELOG.md), version 1.12.2).
- **A hit is the exact service.** A service's database doesn't count as the service.

### The blind test

On 25 December 2026 the rule, developed on Online Boutique alone, was frozen as engine `173e549def5f92a8`. Then the other two systems were downloaded and scored with it. The faulty service came first in

<!-- table outside_first_look -->

118 of 125 in Sock Shop and 97 of 125 in Train Ticket. Together that is 215 of 250 (86.0%, 77 to 94), and 247 of 250 among the first three. BARO named 176, and 225 among the first three.

<!-- end -->

The range in brackets resamples the 50 pairs of service and fault, because five runs of one pair are alike. Before the first score our reader learned the file name these two archives use; the rule wasn't touched. Afterwards it was improved on what it had missed, and that is the rule in the tables above.

### The second blind test

The improved rule was frozen as engine `afaf21314e8f3030`, which was public on GitHub before the next file was downloaded: RE2-SS, 90 more failures in Sock Shop. Five services got six kinds of fault, three times each. One kind, sockets, was new to the rule. Neither the rule nor the reader was changed for it. The faulty service came first in

<!-- table outside_second_look -->

86 of 90 (95.6%, 88 to 100), and 88 of 90 among the first three. BARO named 6, and 86 among the first three.

| What was injected | BARO, first | Secant, first | BARO, first three | Secant, first three |
|---|---|---|---|---|
| Processor | 0% | 100% | 100% | 100% |
| Memory | 20% | 100% | 100% | 100% |
| Disk | 0% | 93% | 93% | 93% |
| Sockets | 0% | 100% | 93% | 100% |
| Network delay | 0% | 80% | 87% | 93% |
| Packet loss | 20% | 100% | 100% | 100% |

<!-- end -->

- **The failures are new, the system isn't:** Sock Shop is one of the three systems the rule was developed on. For systems it had never seen, the first blind test is the one to read.
- **BARO mostly puts another service first here, because of one reading:** a disk counter of `session-db`, silent most of the time, jumps now and then and leads its list in 81 of the 90 failures. The right service usually comes second.

### The learned order of services

Where services report failures, write logs or record requests, the order of services is learned (`secant_court/signs.py`, 64 signs, weights in `signs.json`). It learned from 548 small systems, each drawn at random, run and broken on purpose, from our own [test shop](../SECANT_RESEARCH/README.md), from RCAEval and from two public sources with logs.

Two tests were written down before their systems were recorded, and opened once each. A cell is the share with the faulty service first, with readings, logs and requests:

| Test | Failures | Secant | Among its first three | Rule | BARO |
|---|--:|--:|--:|--:|--:|
| First, kinds of failure it had learned | 80 | 96.3% | 100% | 47.5% | 51.3% |
| First, kinds it had never seen | 56 | 73.2% | 98.2% | 39.3% | 55.4% |
| Second, kinds it had learned | 102 | 95.1% | 99.0% | 38.2% | 52.9% |
| Second, four kinds it had never seen | 24 | 41.7% | 75.0% | 37.5% | 45.8% |

- **When it was sure:** right in 97 of 104 in the first test. In the second, right in 81 of 81 for learned kinds and in 7 of 12 for new ones.
- **BARO reads measurements only,** so it can't use the logs and requests. With measurements only, Secant had 55.6% first in the second test and BARO 51.6%.
- **After the first test** three rules were added and its systems moved to the learning set. The second test measures that version.
- **Logs of OpenStack** ([OpenStack-RCA-Bench](https://zenodo.org/records/20136820), half kept for the test): 31 of 35. **Restarted containers** ([MSDS](https://zenodo.org/records/3549604), 16 of 31 kept): 16 of 16.
- **Eleven quiet signs came later,** for faults that move no reading far: a service that asks more, writes more, never gives memory back, stands still again and again, or answers in a way its askers fail on. Their weights come from 1,302 small systems of tests already opened and 1,108 public cases. They were judged on an eighth test, whose kinds were written down first and which was opened once ([report](../SECANT_RESEARCH/reports/eighth_test.md)). Right answers of the whole program, before and after:

| Eighth test | Systems | With an alert | Without any alert |
|---|--:|--:|--:|
| Kinds it had learned | 56 | 56 → 56 | 52 → 52 |
| Four kinds never seen before | 28 | 22 → 25 | 15 → 22 |
| Four kinds of the test before | 28 | 19 → 19 | 15 → 15 |

- Plans, rules and every miss: [model_evaluation_plan.md](../SECANT_RESEARCH/model_evaluation_plan.md). All groups: [findings.md](../SECANT_RESEARCH/reports/findings.md).

### How much the limits matter

The rule has three limits: what counts as a clear rise, what counts as next to nothing, and how much of the largest rise a service's own resources have to show.

<!-- table outside_limits -->

With the three limits chosen on the other two systems only, the faulty service is named first in 360.6 of 375 failures on average (96.2%). Over all 120 settings that were tried, the result lies between 351 and 362.

<!-- end -->

## When change and error share no word

"Smaller machine type" and "killed" describe one fault in different words. An engineer solves this by asking *what changed after the last healthy run?*, and since this version Secant asks it too (`secant_court/explain.py`). A vocabulary of 22 platform parts in `config/concerns.yaml` then puts a change to the part that failed before other new changes.

- **It only orders leads.** Such an answer always stays LOW, so it can't make a wrong answer sound sure.
- **Two groups, and only one is a fair test.** The texts of *reworded* were written by us, and we had seen them before the vocabulary was written. Read that row as "covered", not as a prediction.
- **The fair test is *reworded by model*:** a local model (qwen2.5:7b) wrote six other descriptions for each of 12 outages. We read three of the six while building. The other three were scored and never read:

<!-- table unread -->

| Wordings | Incidents | First version right | Now right | Now right without a ledger | Settled and wrong |
|---|---|---|---|---|---|
| Read while building | 36 | 10 | 27 | 27 | 0 |
| Never read | 36 | 10 | 14 | 14 | 0 |

<!-- end -->

- On texts nobody had read the gain is smaller, and 36 are too few to be sure of it. This stays the weakest spot.
- Some of the model's texts no longer describe the same fault. None was taken out, so 100% isn't reachable.
- An earlier attempt with 16 concepts and without the question about healthy runs gained four and lost three of 36. It was thrown away.

## Finding the odd day

Made-up series with a weekly pattern, growth and noise. Each fault is watched for 30 days, a single bad day only on that day. A cell says how often it was seen, and on which day in the middle case.

<!-- table detection -->

Seed 20261224.

| Series | What happens | Three sigma, 200 series | Isolation forest, 20 series | Secant, 200 series |
|---|---|--:|--:|--:|
| report against ledger | nothing: false alarms per 100 days | 0.66 | 1.56 | 0.09 |
| report against ledger | one bad day (-20%) | 100% | 80% | 100% |
| report against ledger | level moves (+5%) | 100%, day 1 | 100%, day 1 | 100%, day 1 |
| report against ledger | slow drift (0.2% a day) | 100%, day 1 | 100%, day 1 | 100%, day 1 |
| report against ledger, noisy | nothing: false alarms per 100 days | 0.65 | 1.17 | 0.08 |
| report against ledger, noisy | one bad day (-20%) | 100% | 95% | 100% |
| report against ledger, noisy | level moves (+5%) | 100%, day 1 | 85%, day 1 | 100%, day 1 |
| report against ledger, noisy | slow drift (0.2% a day) | 86%, day 7 | 90%, day 8.5 | 100%, day 9 |
| table volume | nothing: false alarms per 100 days | 0.1 | 1.33 | 0.16 |
| table volume | one bad day (-20%) | 9% | 45% | 70% |
| table volume | level moves (+5%) | 8%, day 5 | 65%, day 7 | 62%, day 7 |
| table volume | slow drift (0.2% a day) | 7%, day 19 | 55%, day 12 | 44%, day 20 |
| table mean | nothing: false alarms per 100 days | 0.06 | 2.28 | 0.06 |
| table mean | one bad day (-20%) | 100% | 95% | 100% |
| table mean | level moves (+5%) | 45%, day 2 | 95%, day 2 | 100%, day 1 |
| table mean | slow drift (0.2% a day) | 20%, day 16 | 75%, day 13 | 100%, day 15 |

<!-- end -->

- **Against a ledger, Secant saw every fault.** A drift of 0.2% a day in a noisy report shows after nine days in the middle case. The three-sigma rule is two days faster, misses one in seven, and raises eight times as many false alarms.
- **The number of rows in a table is the weak spot.** With 3% noise and a weekly pattern, three in ten days with a fifth of the rows missing go unnoticed, and more than half of the slow drifts. The isolation forest sees more of those drifts there, at eight times the false alarms.
- The isolation forest is slow, so it got only 20 series.

## Speed

Every sixth incident, first one version and then the other, on the same laptop with nothing else running.

<!-- table timing -->

Not measured for this version. `python -m bench.publish timing` does it, on a computer with nothing else to do.

<!-- end -->

## Large platforms

The demo company again and again, each time larger, with the same lost revenue. First four sizes of one table, then two with many more models, a quarter of them edited on the same day. *Reading* is copying the evidence out of the warehouse, *investigating* is everything after that.

<!-- table scale -->

Seconds: the middle of 3 runs, and the slowest in brackets.

| Shipments a day | Rows copied | Models | Edited that day | Suspects | Rebuilds | Reading s | Investigating s | Cause |
|---|---|---|---|---|---|---|---|---|
| 420 | 5,460 | 4 | 1 | 10 | 40 | 0.86 (0.93) | 1.18 (1.25) | right, HIGH |
| 10,000 | 130,000 | 4 | 1 | 10 | 40 | 1.41 (1.51) | 1.35 (1.38) | right, HIGH |
| 100,000 | 1,300,000 | 4 | 1 | 10 | 40 | 6.62 (7.23) | 6.01 (7.03) | right, HIGH |
| 300,000 | 3,900,000 | 4 | 1 | 10 | 40 | 14.16 (14.16) | 16.6 (19.18) | right, HIGH |
| 420 | 5,460 | 104 | 26 | 135 | 40 | 3.99 (4.25) | 2.77 (3.01) | right, HIGH |
| 420 | 5,460 | 404 | 101 | 510 | 40 | 10.4 (15.08) | 6.14 (6.39) | right, HIGH |

<!-- end -->

## Language models

Small models on this laptop, on an earlier unseen set (seed 20261225), against the engine of that day.

<!-- table models -->

90 incidents.

| Who answers | Right | Not right, and said it was unsure | Sure and wrong | p against the Court | Brier score | Tokens | Seconds |
|---|---|---|---|---|---|---|---|
| The Court, no model | 78 | 12 | 0 |  | 0.041 | 0 | 0.24 |
| qwen2.5:7b, one prompt | 45 | 0 | 45 | below 0.000001 | 0.327 | 2230 | 3.6 |
| qwen2.5:7b, proposes, the Court decides | 79 | 11 | 0 | 1.00 |  | 1081 | 1.6 |
| qwen2.5:7b, agent with tools | 31 | 21 | 38 | below 0.000001 | 0.358 | 3292 | 3.5 |
| qwen2.5:3b, one prompt | 44 | 0 | 46 | below 0.000001 | 0.324 | 2231 | 1.0 |
| qwen2.5:3b, proposes, the Court decides | 81 | 9 | 0 | 0.25 |  | 1081 | 0.7 |
| qwen2.5:3b, agent with tools | 25 | 0 | 65 | below 0.000001 | 0.473 | 3464 | 0.9 |

<!-- end -->

## What these numbers don't say

- **All incidents are ours.** The people who wrote the engine wrote the incidents. Real platforms will be messier, and results lower.
- **Outside data for one part.** [RCAEval](#data-we-didnt-make) is about measurements only. The replay has never been tried on an outside incident.
- **New incidents, not new kinds of failure.** The seed was never used, but the same generators had made incidents with other seeds, and rules were fixed on those. Looked at one by one were `unity_baddata`, `github_zookeeper`, `timezone_shift`, the company's `day_shift`, and the five wrong answers of seed 108.
- **Families, not incidents, are the real sample.** Three incidents of one family are alike. That is why the intervals resample families.
- **The models are small.** Larger ones weren't tried.
- **Seeds used while building:** 5, 41, 42, 107, 108, 500 to 502, 611, 900, 1001 to 1003, 3001, 4101, 20261224, 20261225, 20261230, 20261231, 20270101, 20270102, 6 to 12, and the frozen set of 326. Rules were changed after looking at them, so they aren't quoted as results here.

## Run it again

```bash
python -m bench.publish fresh --seed 28948203 --n 3                                # the newest first look, about half an hour
python -m bench.publish run --seed 20270227 --n 3 --before path/to/first/version   # half an hour to an hour
python -m bench.foreign write --incidents runs/final/incidents --out runs/final/foreign --every 4
python -m bench.foreign compare --incidents runs/final/incidents --foreign runs/final/foreign --every 4 --out docs/results/other_formats.json
python -m bench.foreign google --seed 20270227 --n 5 --out docs/results/google_cloud.json
python -m bench.scale --work runs/scale --out docs/results/scale.json
python -m bench.rcaeval --data path/to/RE1-OB --out docs/results/rcaeval_re1_ob.json   # from Zenodo, unpacked: RE1-OB.zip, 31 MB
python -m bench.rcaeval --data path/to/RE1-SS --out docs/results/rcaeval_re1_ss.json   # RE1-SS.zip, 79 MB
python -m bench.rcaeval --data path/to/RE1-TT --out docs/results/rcaeval_re1_tt.json   # RE1-TT.zip, 280 MB
python -m bench.rcaeval --data path/to/RE2-SS --out docs/results/rcaeval_re2_ss.json   # RE2-SS.zip, 246 MB
python SECANT_RESEARCH/benchmarking/third_test.py product --code . --test eighth --out docs/results/new_kinds.json
python SECANT_RESEARCH/benchmarking/third_test.py product --code . --test eighth --no-alert --out docs/results/new_kinds_noalert.json
python -m bench.publish tables
```

Keep the computer awake. An investigation may take 15 minutes on the clock, so one that sleeps through them ends as LOW.

The first version is in `archive/original_2026-12-24.zip`, which stays on the team's machine and isn't in Git. Unpack it and pass its folder.
