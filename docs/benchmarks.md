# Benchmarks

## What was fixed before the first look

- **Seed 20270101**, never used before, built on 24 December 2026 at 22:32. Three incidents per failure family, all groups of `bench/suite.py`.
- **Both versions read the same folders.** The first version is the untouched code from `archive/original_2026-12-24.zip`. What is scored is the approval package a person reads, not an inner result.
- **Twice:** with the independent ledger, and with every trace of it removed.
- **Right** means: the named cause is the one that was planted, or the package says false alarm when nothing was planted.
- **Settled** means the package says MEDIUM or HIGH. *Settled and wrong* is the number that matters most, because a person acts on it. A confident cause for an incident where nothing was planted counts as settled and wrong too.
- **Innocent change blamed** counts a harmless change that comes first or is called a cause, at any confidence.
- **Comparison:** exact McNemar test on the same incidents, and an interval that resamples whole failure families, because incidents of one family are alike.
- **No tuning after the first look.** No rule, weight or threshold may change because of an incident here. If something is wrong, it is reported as wrong.

**Two earlier starts gave no number.** They were stopped after a few minutes, because our own tests had found three faults in the new rules: a change blamed only because it quoted the error, a dismissal that said more than was checked, and one that called a second faulty run "corrected". All were repaired, the rules were frozen, and only then were the first scores of this seed seen.

**Earlier measurements,** each on its own unused seed with the same plan:

| Seed | Incidents | Right with a ledger | Right without | Settled and wrong, with and without | What changed afterwards |
|---|---|---|---|---|---|
| 20261224 | 591 | 555 (93.9%) | not kept | 1 and 1 | Any format is read, Google Cloud, limits and quotas as class 7 |
| 20261230 | 591 | 555 (93.9%) | 495 (83.8%) | 0 and 3 | *What changed after the last healthy run?*, a vocabulary of platform parts, and what may be said without a ledger |

The tables are written by `python -m bench.publish tables` from `docs/results/*.json`. No number in them is typed by hand.

<!-- table engine -->

Seed 20270101, 663 incidents. Engine `ec852b890fb8543f`, Python 3.13.5, DuckDB 1.5.6. The same mark stands in every approval package (`court.run.code_config_sha256`), so it can be seen which engine wrote it.

<!-- end -->

## Before and now, with a ledger

<!-- table with_ledger -->

| Version | Incidents | Right (95% interval) | Settled and right | Settled and wrong | Innocent change blamed | True cause cleared | Both causes named | Crashes | Secrets shown |
|---|---|---|---|---|---|---|---|---|---|
| First version | 663 | 501 (75.6%, 72 to 79) | 311 | 36 | 44 | 28 | 28/45 | 0 | 0 |
| Now | 663 | 615 (92.8%, 90 to 94) | 415 | 1 | 0 | 0 | 39/45 | 0 | 0 |

<!-- end -->

### Where the difference comes from

<!-- table origin -->

| Kinds of incident | Incidents | First version right | Now right | First version settled and wrong | Now settled and wrong |
|---|---|---|---|---|---|
| Those the first version was built with | 450 | 413 | 435 | 1 | 1 |
| Added after its audit: legitimate changes, real project, one kind of row, reworded by model | 213 | 88 | 180 | 35 | 0 |

<!-- end -->

- On the kinds of incident the first version was built with, both do nearly equally well. What is gained there is the group *reworded*, whose texts we knew. Part of the total therefore depends on how many incidents of each kind are in the set.
- The real gain is in three kinds that were written after the audit had found the flaw: an honest change on the same day, a real project, damage to one kind of row.

## Before and now, without a ledger

<!-- table without_ledger -->

| Version | Incidents | Right (95% interval) | Settled and right | Settled and wrong | Innocent change blamed | True cause cleared | Both causes named | Crashes | Secrets shown |
|---|---|---|---|---|---|---|---|---|---|
| First version | 663 | 465 (70.1%, 66 to 74) | 311 | 45 | 44 | 28 | 28/45 | 0 | 0 |
| Now | 663 | 595 (89.7%, 87 to 92) | 275 | 1 | 10 | 0 | 29/45 | 0 | 0 |

<!-- end -->

Without a ledger nothing says which of two numbers is the right one. So fewer answers are settled, and more end as a list of names with a question for the owner.

- **44 answers of the first version were settled and wrong, now 3 are.** In the 35 of them where something was planted, the present one names the true cause every time, and keeps 28 of those at LOW.
- **In 22 incidents an innocent change comes first.** All of them are LOW, so nothing is claimed. Typical: a bad edit and an agreed price change on one afternoon. Both move the number, and only the owner knows which was meant.
- **In 6 incidents the first version named the true cause and the present one puts another suspect first,** five times at LOW. Three are a wrong unit next to an agreed edit, two are bad source data, one is an outage.
- A weakness we know: the order of an unsettled list doesn't use how strongly the replay believes in each repair. In the company's price-rise case the replay leans to the bad edit (0.86 against 0.25), and the list still starts with the price rise.

## Is the difference real?

Same incidents, both versions. *Only the first* counts incidents where the first version did well and the present one didn't.

<!-- table paired -->

| Ledger | Question | First version | Now | Only the first | Only now | Difference in points (95%, by family) | p (exact McNemar) |
|---|---|---|---|---|---|---|---|
| yes | Named the cause | 501 | 615 | 4 | 118 | +17.2 (+11.4 to +23.6) | below 0.000001 |
| yes | Was not sure and wrong | 627 | 662 | 0 | 35 | +5.3 (+1.9 to +9.9) | below 0.000001 |
| yes | Blamed no innocent change | 619 | 663 | 0 | 44 | +6.6 (+3.1 to +11.7) | below 0.000001 |
| no | Named the cause | 465 | 595 | 10 | 140 | +19.6 (+13.7 to +26.0) | below 0.000001 |
| no | Was not sure and wrong | 618 | 662 | 0 | 44 | +6.6 (+3.0 to +11.5) | below 0.000001 |
| no | Blamed no innocent change | 619 | 653 | 6 | 40 | +5.1 (+1.5 to +10.1) | below 0.000001 |

<!-- end -->

All six differences hold when whole families are resampled. Without a ledger, blaming fewer innocent changes is the least certain: its interval starts at 1.5 points.

## Every wrong settled answer

<!-- table wrong -->

| Ledger | Incident | Kind | Named | Right would be | Confidence |
|---|---|---|---|---|---|
| yes | 0170 | mandrill wrap | job:atlas_atlas_44 | job:falcon_cargo_86 | MEDIUM |
| no | 0170 | mandrill wrap | job:atlas_atlas_44 | job:falcon_cargo_86 | MEDIUM |

<!-- end -->

It is one incident, with a ledger and without. A database had stopped taking writes, a table further up was slightly unusual that day, and its writer got the blame at MEDIUM. The measurement with seed 20261224 had the same case once. The rule behind it was left alone, because it was found by looking at the final incidents, so this can happen again.

**No real incident was dismissed as a false alarm,** with a ledger or without.

## By group

<!-- table groups -->

| Group | Incidents | First version right | Now right | Now settled | Now settled and wrong | Now right without a ledger |
|---|---|---|---|---|---|---|
| classes | 54 | 54 | 54 | 48 | 0 | 52 |
| two faults | 18 | 18 | 18 | 18 | 0 | 18 |
| outage shapes | 195 | 194 | 194 | 147 | 1 | 190 |
| outages | 54 | 53 | 54 | 54 | 0 | 54 |
| reworded | 36 | 10 | 31 | 0 | 0 | 31 |
| legitimate changes | 54 | 23 | 54 | 39 | 0 | 46 |
| hostile | 60 | 60 | 60 | 35 | 0 | 57 |
| unseen class | 6 | 6 | 6 | 0 | 0 | 6 |
| false alarms | 12 | 12 | 12 | 0 | 0 | 12 |
| weak evidence | 15 | 6 | 6 | 0 | 0 | 6 |
| real project | 63 | 33 | 63 | 51 | 0 | 60 |
| one kind of row | 24 | 12 | 24 | 24 | 0 | 24 |
| reworded by model | 72 | 20 | 39 | 0 | 0 | 39 |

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
| yes | First version | all answers with a name | 630 | 93.7% | 74.3% | 0.216 |
| yes | First version | settled | 347 | 96.5% | 89.6% | 0.094 |
| yes | First version | not settled | 283 | 90.2% | 55.5% | 0.367 |
| yes | Now | all answers with a name | 627 | 85.3% | 92.3% | 0.081 |
| yes | Now | settled | 416 | 97.7% | 99.8% | 0.004 |
| yes | Now | not settled | 211 | 60.8% | 77.7% | 0.233 |
| no | First version | all answers with a name | 661 | 93.5% | 70.3% | 0.249 |
| no | First version | settled | 356 | 96.5% | 87.4% | 0.113 |
| no | First version | not settled | 305 | 90.1% | 50.5% | 0.407 |
| no | Now | all answers with a name | 639 | 80.2% | 89.4% | 0.116 |
| no | Now | settled | 276 | 98.0% | 99.6% | 0.005 |
| no | Now | not settled | 363 | 66.6% | 81.5% | 0.200 |

<!-- end -->

The present chances come from 30 weights, learned from incidents of other seeds. Here they are fitted again from those seeds and tried on the new incidents. Whole failure families were kept out of the learning.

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

Every 4th incident of seed 20270101. Engine `ec852b890fb8543f`.

| The same incidents as | Read | Right | Settled, right | Settled, wrong |
|---|---|---|---|---|
| Our own evidence folder | 166 of 166 | 156 | 105 | 0 |
| One JSON file from a ticket tool | 166 of 166 | 156 | 89 | 0 |
| A tree by service, times as seconds since 1970 | 166 of 166 | 156 | 89 | 0 |
| A folder of CSV files | 166 of 166 | 156 | 89 | 0 |
| Notes, log files and the output of `git log` | 166 of 166 | 154 | 82 | 0 |
| A stream of CloudEvents | 165 of 166 | 155 | 88 | 0 |
| dbt files, GitHub's commit list, a PagerDuty alert, Elastic logs | 166 of 166 | 149 | 65 | 0 |

<!-- end -->

- **What the formats have in common with ours:** the facts. Names of files and fields, the nesting, the way times are written and how a dependency is said are different in each.
- **The first look at the last format was bad, and that is the honest number for a format nobody prepared for.** It was written when the reader was thought to be finished. That reader got 5 of 148 right, and 5 answers were settled and wrong ([the file](results/other_formats_first_look.json) counts 2 right, because it compares names more strictly). It didn't know dbt's qualified table names, took a GitHub commit apart into two records, and lost settings that stand in a group of their own.
- **What changed after it:** those faults were corrected, so the table above is no longer a test on something unseen. Two rules were added for formats that still surprise us. When more than a quarter of the records can't be read, or a suspect's output was never measured, an answer stays LOW unless a replay proves it.
- **What caution costs:** the second rule only applies to foreign formats. That is why fewer right answers are settled there, although the cause named is the same.
- **Five incidents typed by hand** (`tests/handwritten/`) are a small check without our generators: JSON files, loose files from four tools, spreadsheets with a Git log, and a note. The right cause comes first in all five, at LOW, because none holds data to replay. The reader was improved with them in view.
- **What it doesn't show:** all of this was written by us. A stranger's file will hold more surprises. Secant then says what it didn't understand.

## Google Cloud

Eight faults, written as Google Cloud exports them: Cloud Logging, audit logs, BigQuery jobs, Airflow task instances from Composer, a Cloud Monitoring incident, Service Health. Each incident also has harmless changes on the same day.

<!-- table google -->

Seed 20270101. Engine `ec852b890fb8543f`.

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

RCAEval (Pham et al., WWW 2025) holds failures that others injected into running microservices: [Zenodo 14590730](https://zenodo.org/records/14590730), CC BY 4.0. We ran its part RE1-OB, Online Boutique: 125 failures, five services, five kinds of fault, five runs each. The file was downloaded and checked against its published checksum on 24 December 2026, after the engine had been frozen.

<!-- table outside -->

| Of 125 failures | Named first | Among the first three | Avg@5 |
|---|---|---|---|
| Guessing | 7.5% | 22.4% | 0.224 |
| BARO, our copy of the published rule | 23 (18.4%, 11 to 26) | 106 (84.8%) | 0.696 |
| Secant, its telemetry part | 87 (69.6%, 58 to 80) | 117 (93.6%) | 0.888 |

<!-- end -->

<!-- table outside_faults -->

| What was injected | BARO first | Secant first | BARO, first three | Secant, first three |
|---|---|---|---|---|
| Processor | 12% | 56% | 100% | 88% |
| Memory | 16% | 44% | 100% | 100% |
| Disk | 32% | 100% | 96% | 100% |
| Network delay | 24% | 88% | 76% | 100% |
| Packet loss | 8% | 60% | 52% | 80% |

<!-- end -->

- **What is tested:** only `secant_court/telemetry.py`, which asks whose readings left their normal range. There are no queries, no ledger and no history of changes, so the replay has nothing to do. Every method is told when the failure began.
- **What was corrected before any score was seen:** our reader. Three files have rows without a time, and fifty have the time column twice. No rule and no setting was changed, before or after.
- **BARO is our copy of the published rule.** At first it saw all columns and the whole recording, and named the faulty service first in 26 of 125. Then we gave it its data as its authors' code does, and it named 23. The paper prints no result for this part, so we couldn't check our copy against theirs.
- **Where BARO is better:** with a busy processor the service is among its first three every time, and among Secant's in 88%.
- **The ranges in brackets** resample the 25 pairs of service and fault. Five runs of one pair are alike and don't count as five proofs.
- **What Secant gets wrong:** 38 failures. In 30 of them the faulty service is second or third. Of the other eight, five are packet loss.

## When change and error share no word

"Smaller machine type" and "killed" describe one fault in different words. An engineer solves this by asking *what changed after the last healthy run?*, and since this version Secant asks it too (`secant_court/explain.py`). A vocabulary of 22 platform parts in `config/concerns.yaml` then puts a change to the part that failed before other new changes.

- **It only orders leads.** Such an answer always stays LOW, so it can't make a wrong answer sound sure.
- **Two groups, and only one is a fair test.** The texts of *reworded* were written by us, and we had seen them before the vocabulary was written. Read that row as "covered", not as a prediction.
- **The fair test is *reworded by model*:** a local model (qwen2.5:7b) wrote six other descriptions for each of 12 outages. We read three of the six while building. The other three were scored and never read:

<!-- table unread -->

| Wordings | Incidents | First version right | Now right | Now right without a ledger | Settled and wrong |
|---|---|---|---|---|---|
| Read while building | 36 | 10 | 25 | 25 | 0 |
| Never read | 36 | 10 | 14 | 14 | 0 |

<!-- end -->

- On texts nobody had read the gain is small, and 36 are too few to be sure of it. This stays the weakest spot.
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
- **One outside test, of one part.** [RCAEval](#data-we-didnt-make) tests how Secant reads measurements. The replay has never been tried on an outside incident.
- **New incidents, not new kinds of failure.** The seed was never used, but the same generators had made incidents with other seeds, and rules were fixed on those. Looked at one by one were `unity_baddata`, `github_zookeeper`, `timezone_shift`, the company's `day_shift`, and the five wrong answers of seed 108.
- **Families, not incidents, are the real sample.** Three incidents of one family are alike. That is why the intervals resample families.
- **The models are small.** Larger ones weren't tried.
- **Seeds used while building:** 5, 41, 42, 107, 108, 500 to 502, 611, 900, 1001 to 1003, 3001, 4101, 20261224, 20261225, 20261230, 20261231, and the frozen set of 326. Rules were changed after looking at them, so they aren't quoted as results here.

## Run it again

```bash
python -m bench.publish run --seed 20270101 --n 3 --before path/to/first/version   # half an hour to an hour
python -m bench.foreign write --incidents runs/final/incidents --out runs/final/foreign --every 4
python -m bench.foreign compare --incidents runs/final/incidents --foreign runs/final/foreign --every 4 --out docs/results/other_formats.json
python -m bench.foreign google --seed 20270101 --n 5 --out docs/results/google_cloud.json
python -m bench.scale --work runs/scale --out docs/results/scale.json
python -m bench.rcaeval --data path/to/RE1-OB --out docs/results/rcaeval_re1_ob.json   # RE1-OB.zip from Zenodo, 31 MB, unpacked
python -m bench.publish tables
```

Keep the computer awake. An investigation may take 15 minutes on the clock, so one that sleeps through them ends as LOW.

The first version is in `archive/original_2026-12-24.zip`, which stays on the team's machine and isn't in Git. Unpack it and pass its folder.
