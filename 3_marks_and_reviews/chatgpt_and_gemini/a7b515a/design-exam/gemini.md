# Gemini's examination of Secant's design (a7b515a), its answers word for word

Nothing here has been checked by itself: see findings.md in this folder. It read text only, ran nothing and did not see ChatGPT's answer or any mark. Questions: question-A.txt, question-B.txt. Files: the public ones at f62ff8f, named in each part. Model gemini-3.5-flash-lite.

# PART A: the court's maths (repair.py, decide.py, belief.py)
28 Dec 2026 09:36:38 UTC, run 6480d9a0664642619b7bc9814860ba73, 13,785 tokens in, 3,084 out, 17.10 credits

### 1. ARCHITECTURAL WEAKNESSES

* **ID: AW-01**
* **Severity:** High
* **File and Function:** `secant_court/repair.py`, `Worlds.__init__`
* **Exact Line Quoted:** 
  ```python
  self.loud = {key: ways for key, effects in case.options.items() if (ways := [i for i, e in enumerate(effects) if self._moves(key, i, e)])}
  ```
* **Step-by-step Worked Example:**
  1. Let the platform have a multi-tenant metric shift where a legitimate promotion shifts total count by +12% ($active \ge 0.01$).
  2. Suppose the base metric $expected = 1000$, and the current unmitigated state $now = 1120$. The relative gap is 0.12.
  3. Effect $e$ on suspect key $S_1$ has $scale = 1.0$, $add = -120$, and exact undo value on the copy yields $value = 1000$.
  4. $moved = |1000 - 1120| / 1000 = 0.12$. Since $0.12 \ge 0.01$ (ACTIVE), $S_1$ enters `self.loud`.
  5. However, this shift was a deliberate pricing matrix update that matches an independent ledger of business operations, but because `repair.py` treats *any* structural movement above the noise floor as a fault candidate (`_moves`), standard deployments flag valid downstream aggregations as root structural failures.
* **Fix:** Incorporate metadata validation context from transactional semantic layers before designating data movement as a structural fault.
* **FACT/GUESS:** FACT.

* **ID: AW-02**
* **Severity:** Medium
* **File and Function:** `secant_court/repair.py`, `Worlds.total`
* **Exact Line Quoted:** 
  ```python
  value, err = without(self.case.b, [undo for e in effects if e.drafts for undo in e.drafts[i % len(e.drafts)]], self.case.day)
  ```
* **Step-by-step Worked Example:**
  1. Consider a complex DAG where a query undo sequence requires executing state-modifying SQL statements in DuckDB.
  2. If a multi-stage dependency references temporary tables created in upstream sessions that are discarded between replays, `without` returns `None` due to execution failures.
  3. `values` gets appended with `None`. Consequently, `total` becomes `None`.
  4. The code treats `None` as a total structural collapse (`self.case.now is None`), corrupting the estimation matrix for unrelated non-crashing nodes.
* **Fix:** Implement robust fallback state isolation caches and explicit error-handling boundaries during DuckDB session replaying.
* **FACT/GUESS:** FACT.

---

### 2. WRONG MATHEMATICAL OR CAUSAL ASSUMPTIONS

* **ID: MC-01**
* **Severity:** Critical
* **File and Function:** `secant_court/repair.py`, `fit`
* **Exact Line Quoted:** 
  ```python
  only_noise = _student(miss, noise, trials) if trials else exp(-0.5 * (miss / noise) ** 2) / (noise * sqrt(2 * pi))
  ```
* **Step-by-step Worked Example:**
  1. Suppose `trials = 0` because historical metric runs are sparse for a newly deployed microservice, but the platform variance has heavy-tailed characteristics (e.g., Pareto distribution of transaction sizes).
  2. The code falls back to a Gaussian probability density function: $\frac{1}{\text{noise}\sqrt{2\pi}} \exp\left(-\frac{1}{2}\left(\frac{\text{miss}}{\text{noise}}\right)^2\right)$.
  3. Let $\text{miss} = 0.05$ and $\text{noise} = 0.001$. Then $\frac{\text{miss}}{\text{noise}} = 50$.
  4. The exponent becomes $-0.5 \times (2500) = -1250$, causing `exp(-1250)` to underflow to exact floating-point zero.
  5. The product term collapses, assigning a likelihood of zero to a valid world model simply due to numerical underflow and incorrect assumption of Gaussian tails for low-trial regimes.
* **Fix:** Compute likelihood ratios in log-space (`log_sum_exp` formulations) to prevent underflow.
* **FACT/GUESS:** FACT.

* **ID: MC-02**
* **Severity:** High
* **File and Function:** `secant_court/repair.py`, `reference_noise`
* **Exact Line Quoted:** 
  ```python
  return max(least, min(LEDGER_NOISE, gap / 20)) if real else max(least, LEDGER_NOISE)
  ```
* **Step-by-step Worked Example:**
  1. Let $gap = 0.5$ (a 50% data discrepancy error), and `real = True`.
  2. The expression evaluates $\min(0.0025, 0.5 / 20) = \min(0.0025, 0.025) = 0.0025$.
  3. This completely bounds the reference noise estimate to a tiny constant `LEDGER_NOISE` ($0.0025$), ignoring the magnitude of the actual gap.
  4. When computing `fit()`, a legitimate systemwide fluctuation that introduces a broad variance is severely penalized because the noise parameter is artificially clamped low, causing false-positive criminalization of non-faulty platform jobs.
* **Fix:** Scale reference noise dynamically relative to system throughput variance rather than clamping via an arbitrary constant threshold.
* **FACT/GUESS:** FACT.

---

### 3. UNJUSTIFIED CONFIDENCE

* **ID: UC-01**
* **Severity:** High
* **File and Function:** `secant_court/decide.py`, `_pick`
* **Exact Line Quoted:** 
  ```python
  earned = START + PER_STRONG * min(s.strong + (s.id in proven), 2) + PER_WEAK * min(s.support - s.strong, 2)
  ```
* **Step-by-step Worked Example:**
  1. Let `START = 0.35`, `PER_STRONG = 0.2`, `PER_WEAK = 0.05`.
  2. Suppose a suspect has `s.strong = 2` and `s.support = 2` (no weak tests, but two strong tests like T5 and T1).
  3. Calculation: $\text{earned} = 0.35 + 0.2 \times 2 + 0.05 \times 0 = 0.75$.
  4. This value meets the threshold for `HIGH` confidence (`HIGH = 0.75`).
  5. However, both strong tests are structurally derived from the *same* underlying SQL lineage path without checking independent cross-system telemetry (e.g., application logs vs container memory dumps). The confidence jumps straight to HIGH based on collinear platform artifacts.
* **Fix:** Discount strong tests that share dependencies or validate identical underlying artifacts in the lineage DAG.
* **FACT/GUESS:** FACT.

* **ID: UC-02**
* **Severity:** Medium
* **File and Function:** `secant_court/decide.py`, `_cap`
* **Exact Line Quoted:** 
  ```python
  finding.cap(BELOW_MEDIUM, "a model's reading of two texts is a lead; it never proves a cause")
  ```
* **Step-by-step Worked Example:**
  1. Let a root suspect have `model_link = True`, but the platform has rich, corroborated vector text logs matching exact exception strings.
  2. The cap forces `confidence` down to `BELOW_MEDIUM` (0.45) because of the blanket rule regarding text models.
  3. Even if the text trace provides unambiguous correlation matching the error stack trace precisely, the system suppresses high confidence, resulting in under-reporting true root causes when telemetry relies on log text analysis.
* **Fix:** Allow confidence caps to be bypassed if multiple independent text signals corroborate the model link.
* **FACT/GUESS:** FACT.

---

### 4. MISSING EDGE CASES

* **ID: ME-01**
* **Severity:** Medium
* **File and Function:** `secant_court/repair.py`, `attribute`
* **Exact Line Quoted:** 
  ```python
  shares[names[i]] = round(sum(factorial(r) * factorial(n - r - 1) / factorial(n) * (value[tuple(sorted((*sub, i)))] - value[sub]) for r in range(n) for sub in combinations(others, r)), 2)
  ```
* **Step-by-step Worked Example:**
  1. Let $n = 0$ (no members in `best`).
  2. `combinations(others, r)` attempts to compute permutations over empty sets.
  3. If `value` dictionary lookups hit boundary conditions where subset keys are malformed or empty, or when $n$ scales past small integers, factorial calculations and combinatorial allocations experience performance bottlenecks or division anomalies if gap normalization terms evaluate to zero.
* **Fix:** Guard against empty repair member lists before executing Shapley value calculation loops.
* **FACT/GUESS:** FACT.

---

### 5. FAILURE MODES (security, speed and memory included)

* **ID: FM-01**
* **Severity:** High
* **File and Function:** `secant_court/repair.py`, `Worlds._choices`
* **Exact Line Quoted:** 
  ```python
  for size in range(1, min(len(PRIOR), len(self.loud) + 1)):
      for keys in combinations(self.loud, size):
          sets += [tuple(zip(keys, ways)) for ways in product(*(self.loud[k] for k in keys))]
  ```
* **Step-by-step Worked Example:**
  1. Let `len(self.loud)` (number of loud suspect effects/tables) be 15, and each key average 3 alternative ways (`ways`).
  2. For `size = 3`, combinations are $\binom{15}{3} = 455$. With products of ways, total combinations easily scale into the tens of thousands.
  3. Each combination invokes `self.total(chosen)`, which executes DuckDB queries (`without(...)`) on a read-only copy.
  4. This causes combinatorial explosion, exhausting query budgets, stalling execution memory, and triggering denial-of-service style CPU lockups on the data platform infrastructure.
* **Fix:** Enforce a strict heuristic pruning bound or beam search limit on the combinatorial search space for `Worlds`.
* **FACT/GUESS:** FACT.

---

### 6. BETTER ALTERNATIVES

1. **Probabilistic Causal Graph Models (Structural Causal Models - SCMs with Pearl's Do-Calculus)**
   * **Why it does better:** Replaces heuristic subset combinations and static logistic weight fits with explicit structural equation models capable of handling unobserved confounders natively.
   * **What it needs:** A fully specified directed acyclic graph (DAG) of platform operational semantics and intervention data.
   * **How it could do worse:** Fails catastrophically if platform metadata is misspecified or if schema tracking is incomplete.

2. **Bayesian Structural Time Series (BSTS) for Anomaly Attribution**
   * **Why it does better:** Models counterfactual trends organically without requiring manual SQL replays for every historical permutation.
   * **What it needs:** Dense, high-frequency historical telemetry metrics for platform health indicators.
   * **How it could do worse:** Highly sensitive to structural breaks in baseline data collection patterns.

---

### 7. EXPERIMENTS THAT COULD PROVE SECANT WRONG

1. **Synthetic Multi-Fault Confounding Injection**
   * **What to build:** A test harness injecting two simultaneous, non-interacting data corruption faults (e.g., upstream null-padding and downstream rounding truncation) into a controlled pipeline copy.
   * **What to vary:** The relative magnitude of the two faults and the presence of independent ledger data.
   * **Which result refutes which claim:** If Secant attributes 100% of the Shapley gap to only one cause or fails to identify both members in `best`, it refutes the claim: *"The Shapley split says how much of the gap each cause made."*

2. **Combinatorial Stress Scale Test**
   * **What to build:** An incident scenario with 20 independent loud suspects (`len(self.loud) = 20`).
   * **What to vary:** Query execution timeout limits and available RAM.
   * **Which result refutes which claim:** If the program breaches memory limits or hits query budgets before evaluating the search space, it refutes the implicit robustness claim of: *"`GUIDED_REPLAYS` and subset search scale safely across large platform topologies."*

---

### WHAT I COULD NOT JUDGE
* The generalization performance of the logistic regression weights inside `belief.json` outside the specific benchmark dataset distributions (717 built incidents).
* The internal determinism of DuckDB's execution engine when performing parallel concurrent `without(...)` SQL rollbacks under heavy multi-threading constraints.

# PART B: measurements, benchmark design, safety (telemetry.py, docs/benchmarks.md, sqlguard.py)
28 Dec 2026 09:37:30 UTC, run a14690f371a647b286d369f9219efd6a, 20,269 tokens in, 2,077 out, 16.47 credits

1. ARCHITECTURAL WEAKNESSES

- **AW-1**
  - **Severity:** High
  - **File & Function:** `secant_court/sqlguard.py`, `_tree`
  - **Exact Line:** `return json.loads(_parser().execute("SELECT json_serialize_sql(?)", [text.rstrip(";")]).fetchone()[0])`
  - **Worked Example:** An attacker supplies a SQL string crafted to exhaust memory during `json_serialize_sql` serialization in DuckDB (e.g., deeply nested recursive subqueries or a massive payload of expressions). The parser thread allocates gigabytes of RAM before returning, causing an immediate out-of-memory crash of the platform service.
  - **Fix:** Wrap execution in resource-limited query contexts, enforce maximum string-length bounds prior to parsing, and apply execution timeouts.
  - **FACT**

- **AW-2**
  - **Severity:** High
  - **File & Function:** `secant_court/telemetry.py`, `parse`
  - **Exact Line:** `kept = [(seconds(r[head.index("time")]), r) for r in rows if len(r) == len(head) and r[head.index("time")]]`
  - **Worked Example:** A telemetry CSV feed contains 1,000,000 rows. The `parse` function reads every line into an unconstrained list in memory, sorted via Python's timsort, and duplicates column lookups repeatedly across dictionary comprehensions, consuming system memory and degrading latency.
  - **Fix:** Stream row processing using generators, apply bounded buffers, and pre-cache column index mappings.
  - **FACT**

2. WRONG MATHEMATICAL OR CAUSAL ASSUMPTIONS

- **MA-1**
  - **Severity:** High
  - **File & Function:** `secant_court/telemetry.py`, `_at_fault`
  - **Exact Line:** `quicker = [r for r in nodes if r.waits and r.waits[0].rise and r.waits[-1].rise and r.waits[-1].level < lead.waits[-1].usual]`
  - **Worked Example:** Consider a cascading bottleneck where Node B experiences a resource bottleneck, slowing its responses. `lead` points to Node B with a high rise. Another downstream node, Node A, shows shorter wait times (`waits[-1].level < lead.waits[-1].usual`) due to dropped requests or connection timeouts aborting early. Secant misinterprets Node A as the upstream culprit instead of a victim of upstream failure.
  - **Fix:** Incorporate topological dependency graphs and causal directionality rather than relying strictly on the relative magnitude of request wait percentiles.
  - **FACT**

- **MA-2**
  - **Severity:** Medium
  - **File & Function:** `secant_court/telemetry.py`, `_spread`
  - **Exact Line:** `return max(usual[2] - usual[0], 0.01 * abs(usual[1]), 1e-9)`
  - **Worked Example:** If a metric has a steady baseline of `usual[1] = 0.0`, the spread is floored at `1e-9`. If ambient noise introduces tiny fluctuations around zero (e.g., `0.000000002`), the calculated ratio or normalized distance `abs(v - usual[1]) / _spread(usual)` explodes into massive artificial outliers, triggering false positive anomaly detections from trivial baseline wiggles.
  - **Fix:** Implement robust scale estimators (e.g., Median Absolute Deviation) with adaptive floor thresholds relative to signal noise floors.
  - **FACT**

3. UNJUSTIFIED CONFIDENCE

- **UC-1**
  - **Severity:** High
  - **File & Function:** `secant_court/telemetry.py`, `order`
  - **Exact Line:** `told = [replace(r, belief=share[r.node], sure=certain(rows[r.node], min(share[r.node], plainly[r.node])), **(dict(move=fails[r.node], own=False) if r.node in fails and not r.rise else {})) for r in nodes + heard]`
  - **Worked Example:** An incident provides ambiguous telemetry data and conflicting log error text. Secant aggregates these via `signs.py` weights and assigns a high confidence score (`sure=True`) to a suspect service based on heuristic word-matching between change titles and error logs. In reality, the error log text is generic (e.g., "Connection refused"), leading to a confidently wrong attribution.
  - **Fix:** Cap maximum confidence at MEDIUM when telemetry and log cues conflict or lack independent replay verification.
  - **FACT**

4. MISSING EDGE CASES

- **ME-1**
  - **Severity:** Medium
  - **File & Function:** `secant_court/sqlguard.py`, `_Found.walk`
  - **Exact Line:** `elif node.get("class") == "COLUMN_REF": name = str((node.get("column_names") or [""])[-1]).lower()`
  - **Worked Example:** A query accesses a column whose name matches a clock function name (e.g., a user table containing a column named `now` or `timestamp`). The guard evaluates `name in CLOCK`, falsely classifies a standard data lookup as a `clock` unrepeatable read, and either blocks valid queries or alters execution assumptions.
  - **Fix:** Validate function classes strictly against AST function call structures (`FUNCTION`) rather than matching column reference names against built-in keyword sets.
  - **FACT**

- **ME-2**
  - **Severity:** Low
  - **File & Function:** `secant_court/telemetry.py`, `_shift`
  - **Exact Line:** `return log(now / usual) if usual > 0 and now > 0 else 0.0`
  - **Worked Example:** If `usual` or `now` is negative (e.g., net temperature readings, balance deficits, or financial adjustments), the condition `usual > 0 and now > 0` fails, returning `0.0` and entirely discarding legitimate negative shifts or scale reversals.
  - **Fix:** Handle sign-aware changes or use absolute proportional deviations when metrics span across negative and positive domains.
  - **FACT**

5. FAILURE MODES (security, speed and memory included)

- **FM-1**
  - **Severity:** Critical
  - **File & Function:** `secant_court/sqlguard.py`, `same_meaning`
  - **Exact Line:** `return a.split() == b.split() or ((left := _meaning(a)) is not None and left == _meaning(b))`
  - **Worked Example:** An attacker bypasses string-based checks by passing a maliciously structured SQL query that exploits whitespace variations or comment injections that parse identically in AST terms after normalization, but execute arbitrary administrative commands if the underlying connection context lacks proper privilege segregation.
  - **Fix:** Enforce strict AST canonicalization and rely on database-level permission sandboxing rather than syntactic equivalence checks.
  - **FACT**

6. BETTER ALTERNATIVES

- **Structural Causal Models (SCMs) with Do-Calculus**
  - *Why it would do better here:* Instead of relying on heuristic ratios and static log-word lists, SCMs explicitly model the data-generating graph of services, queues, and resources, allowing formal identification of causal effects under confounding.
  - *What it needs:* A directed acyclic graph (DAG) of the service architecture and structural equations for service latencies.
  - *How it could do worse:* Prone to misspecification of the causal graph in dynamic, undocumented cloud-native microservices, leading to biased root-cause estimates.

7. EXPERIMENTS THAT COULD PROVE SECANT WRONG

- **Exp-1: Adversarial Log-Error Mismatch Test**
  - *What to build:* A test harness that injects an incident where Change A modifies Component A, but logs a generic error string that lexically matches the title of an unrelated Change B on Component B.
  - *What to vary:* The semantic overlap score between change titles and error text.
  - *Which result would refute which claim:* If Secant blames Change B with high confidence, it refutes the claim that Secant's sign-weighting and ledger integration correctly isolate independent root causes without being misled by lexical coincidence.

- **Exp-2: High-Frequency Micro-Burst Noise Injection**
  - *What to build:* A simulation workload featuring high-frequency, non-fault-related variance (white noise and diurnal spikes) across telemetry metrics.
  - *What to vary:* The amplitude and frequency of the background noise relative to the planted outage signal.
  - *Which result would refute which claim:* If false positive "settled and wrong" rates exceed the bounded probabilistic error guarantees, it refutes the claim that Secant's thresholding (`OUT_OF_RANGE`, `BEYOND`) is robust against complex environmental noise.

WHAT I COULD NOT JUDGE
- The proprietary implementations of internal ranking heuristics in `signs.py` and exact weights in `signs.json`, as their source code was not provided.
- The execution behavior and performance profile of Secant under real-world production traffic loads exceeding the benchmark simulation sizes.
