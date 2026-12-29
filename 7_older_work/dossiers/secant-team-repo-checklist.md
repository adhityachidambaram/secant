# Secant team repo: checklist to match the upgraded design

Repo read: github.com/adhityachidambaram/secant, commit c0d920c (Dec 23). Read only; nothing pushed.
Reference code: secant-court (in the project folder and secant-court.zip). Specs S1–S10: engineering dossier, section A4.

## Before Level 1 (Dec 24, 23:59 IST)
- [ ] Ask the organisers whether reusing this repo fits Rule 11
- [ ] Add the Court: copy secant_court/court.py logic into agent/court.py (census, T1–T7, T7u, T7c, LINK, replay, verdicts, confidence) — S2
- [ ] harness/checks.py: replace keyword verdicts with a call to the Court — S2
- [ ] p2/counterfactual.py: remove hard-coded tables (orders, customers, fx_reference, fx_used); use the Court's replay of stored SQL, schema and source rows — S2
- [ ] Add tools/adapter.py: IncidentBundle JSON <-> Court bundle folder, with contract tests — S2
- [ ] schemas/incident_bundle.py: add an optional independent reference (ledger)
- [ ] agent/observe.py: false alarm from the ledger, rerun check and row guard, not from self_recovered or INFO
- [ ] guardrails/injection_guard.py: add base64 decoding, look-alike folding, zero-width removal, split-line joining
- [ ] config/redaction_patterns.yaml: add GitHub tokens, private-key blocks, cloud secret keys, Bearer tokens, "secret/token =" lines; mask database errors
- [ ] guardrails/uncertainty_checker.py: take confidence and band from the Court; keep C's signals in the closure gate; add calibrated_p
- [ ] harness/closure_gate.py: also block HIGH on PLAUSIBLE rivals and a spent query budget
- [ ] agent/gate.py: approve / reject / send back bound to the plan hash; no applied state
- [ ] agent/graph.py, telemetry/trace_writer.py: deterministic ids; hash-chained trace
- [ ] One SECANT_MODEL_ID for config and code; declare the model actually used
- [ ] dual_llm/llm_client.py: import httpx lazily so the tests run without it
- [ ] Rename the replay tool read_counterfactual; regenerate tools/tools_manifest.lock.json
- [ ] Update tests/test_playbooks.py count if playbooks change
- [ ] Copy the 47 secant-court tests into tests/; all must pass
- [ ] Re-run the 8 trap bundles; answers must not get worse

## Level 2 and after
- [ ] agent/remedy.py: minimal diff, validated on a copy, risks, rollback
- [ ] tools/gitread.py: read-only git log, show, blame, diff
- [ ] bench/ and datagen/: Forge, bench, red team, random mix
- [ ] S1 model baselines; S3 external data; S4 safe replay; S5 approval nonce; S6 link judge; S7 bisect; S8 drift; S9 cost; S10 runbook
