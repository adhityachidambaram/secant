# Secant: design document (draft, 4 pages)

## 1. Problem and promise
- One abnormal signal in; what broke, where, why and what to change out; an engineer decides.
- Promise: the model may accuse any change; only a read-only test run by code can convict it.

## 2. Architecture
- Load and guard: tolerant loader; secrets masked in logs, commit messages, tickets and every evidence string; instruction-like text in logs, commit messages, ticket text, alert text and source-data values flagged and kept as data.
- Observe: false alarm against an independent ledger; severity from money gap, SLA deadline and failed-job spread; alert grouping by shared suspicious upstream job or failing dependency; first affected component.
- Investigate: suspect census of every change in the window, every failed run, every shared dependency the playbooks name; the planner model adds suspects with written predictions.
- The Court: T1 timing, T2 lineage path, T3 healthy-output metrics, T3n error novelty, T4 siblings, T5 undo replay on a read-only copy (SQL, schema, source data), T6 precedent, LINK, T7 input symptom.
- Diagnose: verdict rules, earned confidence, causal chain, missing evidence, recorded loop-back, hash-chained trace.
- Level 2: remedy per playbook (revert, restore value, restore role, quarantine rows, wait, escalate), labelled PROPOSED_NOT_APPLIED, validated on the copy, with risks, blast radius and rollback; approval bound to a plan hash; no applied state.

## 3. The investigation framework
- Playbooks: one YAML per class (`playbooks/`): domain, error families, the shared dependency a family points at, change kinds, allowed fixes, validation.
- Generic fallback: an unseen error is grouped by its own signature when it names a shared dependency; every change still faces T1, T2, T3 and T5.
- Adding a class: copy a playbook, add a Forge recipe, run the tests and the bench (`playbooks/ADD_A_CLASS.md`).

## 4. Confidence
- c = 0.35 + 0.2·min(strong, 2) + 0.05·min(weak, 2) − 0.25 if another root survives.
- Caps: 0.45 when change history or logs are missing; 0.55 for a PLAUSIBLE pick, 0.35 on a tie.
- Bands: HIGH ≥ 0.75, MEDIUM ≥ 0.5, LOW below.

## 5. Guardrails
- Read-only: the snapshot is attached READ_ONLY; SQL that is not a read is refused and logged; the Git reader runs only log, show, blame, diff, rev-parse, ls-files, cat-file.
- Untrusted data never reaches a model with tools; masked before any model call and again on output.
- Reproducibility: every package carries run{} (version, code and configuration fingerprint, model, prompts, seed, budget); see docs/REPRODUCIBILITY.md and prompts/.
- The gate is mandatory at every confidence; the package never says applied.

## 6. Results (reference Court, no model)
- 910 blind incidents across 10 sets; root cause right in every set; 0 confident-but-wrong; HIGH right 100% of the time.
- Real-outage replays: first untuned run 40/70; after three general fixes 140/140; second wave 60/60 on its first run.
- Two causes: both confirmed 49/60 (was 13/30). Alert storms grouped 270/270.
- Ablation: removing LINK drops accuracy to 79.5% with 24 confident-wrong; removing T3 drops it to 75%.

## 7. Known limits
- One author wrote the Forge and the Court; organiser bundles are unseen.
- Two changes on the same job (a code release and a harmless config edit) stay tied; the model must judge.
- Live GCP adapters are not built; bundles are read as exported files.


## Added Dec 22 night (red team and team ideas)
- Claims: a claim frame points at evidence ids; values are copied verbatim; a missing id fails closed as UNVERIFIED (team idea 1).
- Planner view and taint: a planner model sees ids, verdicts and test names only; evidence is tagged untrusted or computed (team idea 2).
- Harness: duplicate-query cache, per-incident query budget, typed tool failures in missing evidence (team idea 3).
- Closure gate: HIGH only when every path table has metrics, no rival on the path is open, claims verify and the budget held (team idea 4).
- Draft playbook for unseen errors, never loaded automatically; correlation-preserving masking tags (team idea 5).
- Attribution: Shapley split of the recovered gap among up to five replayable causes, with the residual shown; NOT_QUANTIFIABLE when an undo overshoots.
- Outcomes: VERIFIED, PARTIAL, INCONCLUSIVE, NO_CORRUPTION_FOUND; hypotheses CONFIRMED, REFUTED, INCONCLUSIVE, SYMPTOM.
- New general tests: replayed rows, write footprint from logs, component reach, quote rule, placebo, stable reference tables, join-key uniqueness.
- Robustness: tolerant loader, UTC clock normalisation, SQL comments stripped before the read-only check, refused SQL masked.

## Dec 23 additions (after an outside flaw audit)

- Injection scan decodes base64, folds look-alike letters and joins lines split across log records; more secret formats masked.
- T1 does not clear a change within 120 s after the alert (clock skew).
- LINK also matches words from the same playbook vocabulary.
- Long histories use a same-weekday median and MAD check.
- planner_view gives suspects opaque handles (S1, S2…).
- T7u names the job that wrote a broken input when nothing else survives.
- No ledger: the report's own history is the reference, it is listed as missing, and the answer is never HIGH.
- Database error text is masked; every package states its replay scope and a calibrated probability.
- Blind batches: wave 6 (8 shapes drawn at random) and two random mixes, each run once.
