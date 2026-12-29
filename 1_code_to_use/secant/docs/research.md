# Research and data behind Secant

Title, authors and number of every source were checked on 24 December 2026 against its arXiv or publisher record. *In code* names the file that carries the idea.

## Methods turned into code

| Source | Idea taken | In code | How its contribution is measured |
|---|---|---|---|
| Halpern and Pearl, *Causes and Explanations: A Structural-Model Approach, Part I*, BJPS 2005, [cs/0011012](https://arxiv.org/abs/cs/0011012) | A cause is minimal: take any part of it away and the effect isn't explained | `secant_court/repair.py` | Incidents with an innocent change that also moves the number (`legitimate_changes`) |
| Zeller and Hildebrandt, *Simplifying and Isolating Failure-Inducing Input*, IEEE TSE 28(2), 2002 | Search a stack of changes by halves | `secant_court/undo.py`, `edits.py` | Stacks of up to 64 edits, number of replays bounded in a test |
| Page, *Continuous Inspection Schemes*, Biometrika 41, 1954, [doi](https://doi.org/10.1093/biomet/41.1-2.100) | Small excesses add up (CUSUM) | `secant_court/trend.py` | Drift of 0.2% a day, against three-sigma and an isolation forest |
| Angelopoulos and Bates, *A Gentle Introduction to Conformal Prediction*, [2107.07511](https://arxiv.org/abs/2107.07511) | A list of names that holds the truth at a chosen rate | `secant_court/belief.py`, `bench/train_belief.py` | Share of lists that hold a true cause, on new failure families |
| Guo et al., *On Calibration of Modern Neural Networks*, ICML 2017, [1706.04599](https://arxiv.org/abs/1706.04599) | Compare what is stated with what is true | `bench/stats.py` | Brier score and calibration error |
| Schelter et al., *Automating Large-Scale Data Quality Verification* (Deequ), PVLDB 11(12), 2018, [pdf](https://www.vldb.org/pvldb/vol11/p1781-schelter.pdf) | Table measurements by day as the base for finding odd days | `secant_court/health.py`, `ingest/warehouse.py` | Part of every incident; switched off as T3 |
| Debenedetti et al., *Defeating Prompt Injections by Design* (CaMeL), [2503.18813](https://arxiv.org/abs/2503.18813) | Plan and untrusted data stay apart | `dual_llm/` | Planted instructions in every field, prompts captured |
| Solatorio, *Proof-Carrying Numbers*, [2509.06902](https://arxiv.org/abs/2509.06902) | A number is shown only if a check ties it to its source | `claims/renderer.py`, `secant_court/claims.py` | A claim without evidence turns `UNVERIFIED` |
| Wang et al., *MCPTox*, [2508.14925](https://arxiv.org/abs/2508.14925) | Tool descriptions can be poisoned, so they are pinned by hash | `harness/manifest_lock.py` | A changed description stops the start |
| Pei et al., *Flow-of-Action*, WWW 2025, [2502.08224](https://arxiv.org/abs/2502.08224) | Written procedures guide an investigation; new ones can be drafted | `playbooks/` | The draft for an unknown error is loaded and matches it |
| Pham et al., *BARO*, FSE 2024, [2405.09330](https://arxiv.org/abs/2405.09330) | Rank services by how far they left their own past | `secant_court/telemetry.py` (own version); the original rule is the baseline in `bench/rcaeval.py` | 465 outside failures in three systems: [benchmarks.md](benchmarks.md#data-we-didnt-make) |
| Robertson and Zaragoza, *BM25 and Beyond*, FnTIR 3(4), 2009, [doi](https://doi.org/10.1561/1500000019) | Ranked text search | `service/knowledge.py` (SQLite's own) | A decided incident is found again |
| Wilson 1927 [doi](https://doi.org/10.1080/01621459.1927.10502953); McNemar 1947 [doi](https://doi.org/10.1007/BF02295996) | Honest intervals and paired comparison | `bench/stats.py` | Checked against known values |

## Studies that shaped decisions

| Source | What it says | What we did about it |
|---|---|---|
| Kim et al., *Why Do AI Agents Systematically Fail at Cloud Root Cause Analysis?*, [2602.09937](https://arxiv.org/abs/2602.09937) | 1,675 runs, 12 kinds of failure. Misread data and unfinished investigations stay even with stronger models | Code reads the data. A closure gate stops HIGH while a rival is open |
| Wang et al., *Cloud-OpsBench*, [2603.00468](https://arxiv.org/abs/2603.00468) | Right answers often hide investigations that never gathered the evidence | An answer without evidence can't be approved |
| Pham et al., *RCAEval*, WWW 2025, [2412.17015](https://arxiv.org/abs/2412.17015) | 735 failures in three microservice systems | Its first part, 375 failures, and 90 of the second, run with `bench/rcaeval.py` |
| *LLM-Redactor*, [2604.12064](https://arxiv.org/abs/2604.12064) | Masking names still leaks who is meant by role and context | We mask, and say that masking isn't anonymity. The planner sees no text at all |

## Closest prior work

The work closest to ours, for comparison.

- **DataTrace**, [2611.18926](https://arxiv.org/abs/2611.18926): benchmark for data agents that must find a root cause and show evidence. Closest in subject. It measures agents; it isn't an engine that undoes a change against a ledger.
- **Budhathoki et al.**, ICML 2022, [1912.02724](https://arxiv.org/abs/1912.02724): splits an outlier among its causes. Needs a causal graph and a model of every step. Secant runs the real queries instead.
- **CausalFlow** [2605.25338](https://arxiv.org/abs/2605.25338), **Causal Agent Replay** [2606.08275](https://arxiv.org/abs/2606.08275), **ReplayRCA** [2610.41025](https://arxiv.org/abs/2610.41025): replay to explain why an *agent* failed. Same principle, another object.
- **Products**: Monte Carlo and Datadog Bits test hypotheses with a model; Dynatrace walks a known topology. We haven't compared against any of them.

**What is ours is the combination:** the repair that restores an independent ledger decides, computed on a read-only copy with the platform's own queries, with checked confidence and a human gate, for data platforms. No single part is new.

## Evidence against us

- **Bi and Zhang**, *Free to Look, Free to Reason*, [2610.35767](https://arxiv.org/abs/2610.35767): on 90 microservice failures, middle-sized models with simple tools beat five hand-built agents and the methods without a model. Our model baselines are small local models, so larger ones may do better than our table shows.
- Our answer isn't "models can't". It is that a person who has to approve a rollback needs a proof, and a replay is one. Where nothing can be replayed, our advantage is small.

## Data

| Data | Where from | Used for | Licence |
|---|---|---|---|
| Built incidents | `bench/scenarios/`, from a seed | Tests, belief, benchmark | Ours, MIT |
| 83 public outages, rebuilt as small pipelines | Public post-mortems, each named in `bench/scenarios/forge.py` (65) or `bench/scenarios/outages.py` (18) | Benchmark groups `outage_shapes`, `outages`, `reworded` | Facts retold; no text or logs copied |
| A small company with Git, warehouse, runs, logs, ledger | `demo/shop.py` | Demo, group `real_project` | Ours, MIT |
| RCAEval, parts RE1 and RE2-SS | [Zenodo 14590730](https://zenodo.org/records/14590730) | The telemetry rule was developed on RE1, after a blind test on two of its three systems, and then scored blind on RE2-SS. Not in this repository; only our scores are | CC BY 4.0 on Zenodo |
| RCAEval, the rest of RE2 and all of RE3 | [Hugging Face](https://huggingface.co/datasets/phamquiluan/RCAEval) | Kept for testing the learned order of services | MIT there, CC BY 4.0 on Zenodo |
| Recordings of a small shop with real faults, and variations | `SECANT_RESEARCH/` | Learning and testing the order of services, split by kind of failure | Ours, MIT |
| Published incidents | [SECANT_RESEARCH](../SECANT_RESEARCH/README.md) | Which failures happen; no scores | Addresses and our own notes only |

### Where the outages come from

Each is a small pipeline rebuilt from a public account: the same kind of cause and symptom, with unrelated changes added as decoys. They are not the companies' logs. One line per outage stands in `bench/scenarios/forge.py` and `bench/scenarios/outages.py`. Direct sources for the second group:

[LangSmith](https://www.langchain.com/blog/langsmith-incident-on-may-1-2025),
[Pub/Sub](https://status.cloud.google.com/incidents/ghMho2Gka33Exr9UNavz),
[a silent parser](https://hackernoon.com/we-lost-millions-of-records-heres-how-i-caught-it-fixed-it-and-built-a-monitoring-system-in-one),
[Datadog](https://www.datadoghq.com/blog/engineering/2023-03-08-deep-dive-into-platform-level-impact/),
[UniSuper](https://cloud.google.com/blog/products/infrastructure/details-of-google-cloud-gcve-incident),
[Uber](https://techcrunch.com/2017/05/23/uber-says-it-accidentally-underpaid-drivers-in-new-york-city/),
[Equifax](https://ag.ny.gov/sites/default/files/settlements-agreements/equifax_information_services_assurance_of_discontinuance_2025.pdf),
[Facebook](https://techcrunch.com/2016/09/22/facebook-miscalculation-significantly-inflated-average-video-view-times-for-years/),
[Unity](https://roic.ai/quote/U/transcripts/2022-year/1-quarter),
[Samsung Securities](https://en.wikipedia.org/wiki/Samsung_Securities),
and [danluu/post-mortems](https://github.com/danluu/post-mortems) for the rest. The team collected these links on 23 December; they weren't opened again.

### From raw data to answer

- *Features:* per table and day: rows, mean of the amount, share of duplicates, the values each short text column takes; more is read from the copy when a table looks odd. Per suspect: the outcome of each test, listed in `secant_court/belief.json`.
- *Learning:* one ridge logistic regression with 30 weights, readable in `secant_court/belief.json`. It states a chance. It never picks the cause.
- *Leakage:* whole failure families are held out, never single incidents, because incidents of one family look alike. Families in `held_out()` were never trained on. The incidents of the final benchmark were built after all rules and weights were fixed.
- *Contribution:* each test is switched off in turn; see [benchmarks.md](benchmarks.md).

## Tried and dropped

| Idea | Result |
|---|---|
| Sentence embeddings (Reimers and Gurevych, *Sentence-BERT*, [1908.10084](https://arxiv.org/abs/1908.10084)) to match a change with an error in other words | Two models: 59% and 67% of pairs right, a guess gives 25%. A wrong link costs more than a missing one |
| A language model that may settle a case | `qwen2.5:3b` was sure and wrong 3 times out of 10 in an earlier test. It may only reorder open leads |
| Isolation forest for odd days | Kept as a baseline only; see the detection table |

## Corrections to what the project said before

| Before | Correct |
|---|---|
| "Proof-Carrying Claims (2026)" | No paper of that name found. The idea is *Proof-Carrying Numbers*, 2025 |
| "OpsHarness (2026)" | No such paper found. Removed. A repository of that name exists; it was not used |
| "Cloud-OpsBench: 754 cases" | Right for the current release: 754 cases, 57 fault types. An earlier version of this page said 452 cases, 40 kinds |
| "Prover–Verifier (Google, Micron)" | It is ChipAgents, about chips |
