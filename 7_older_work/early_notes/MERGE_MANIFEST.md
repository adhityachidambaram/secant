# Merge manifest

Base: the team's commit `c0d920c` (github.com/adhityachidambaram/secant, `main`). This branch adds clean commits on top.
Colours match the 10-minute dossier: **BLUE** = the team's idea, kept; **GREEN** = added; **RED** = removed or replaced.
Every row names the files that carry it and the tests that check it. `SC` = `tests/test_secant_court.py`, `M` = `tests/test_merge.py`.

Run everything: `sh scripts/run_all.sh` (91 tests, all bundles, Court demo, usage declaration, baselines).

## BLUE: team ideas kept (19)

| # | Item | Files | Tests |
|---|---|---|---|
| K1 | Dual-LLM split + taint tags; suspects shown to the planner as opaque handles S1, S2 | `dual_llm/planner.py`, `dual_llm/extractor.py`, `secant_court/claims.py` (`planner_view`) | `tests/test_injection.py`, SC `test_planner_view_never_contains_untrusted_text` |
| K2 | Proof-carrying claims | `claims/renderer.py`, `guardrails/citation_verifier.py`, `secant_court/claims.py` | `tests/test_citations.py`, SC `test_claims_are_rendered_from_evidence_and_fail_closed`, SC `test_verifier_drops_unsupported_sentences` |
| K3 | Evidence-closure gate (+ open PLAUSIBLE rivals in the Court's gate) | `harness/closure_gate.py`, `secant_court/court.py` (closure) | `tests/test_harness.py::test_closure_gate_blocks_open_hypotheses_and_uninspected_nodes`, SC `test_closure_gate_blocks_high_when_the_path_is_not_inspected` |
| K4 | Anti-loop harness, budgets, tool failures as missing evidence; run fingerprint | `harness/cycle_detector.py`, `config/budgets.yaml`, `secant_court/court.py` (`run`) | `tests/test_harness.py::test_cycle_detector_and_stagnation`, SC `test_same_query_is_never_run_twice` |
| K5 | Correlation-preserving masking (+ JWT, private keys, GitHub, Bearer, cloud secrets; email and IP adopted into the Court) | `guardrails/redactor.py`, `config/redaction_patterns.yaml`, `secant_court/court.py` (`SECRET_PATTERNS`) | `tests/test_redaction.py`, SC `test_redaction_keeps_correlation_without_the_secret`, SC `test_more_secret_formats_are_masked`, SC `test_database_errors_are_masked_before_they_become_evidence` |
| K6 | Draft playbook for an unseen class, never loaded | `agent/gate.py` (`proposed_draft_playbook`), `secant_court/court.py` | SC `test_unseen_failure_gets_a_draft_playbook_that_is_not_loaded` |
| K7 | Counterfactual verification (undo on a read-only copy, fidelity 0.2%, placebo day, active-cause rule) | `p2/counterfactual.py`, `secant_court/court.py` (T5) | `tests/p2/`, SC `test_each_class_finds_its_cause` |
| K8 | Blame split between two causes (Shapley, residual, NOT_QUANTIFIABLE) | `p2/attribution.py`, `secant_court/court.py` | `tests/p2/test_p2.py::test_p2_worked_example_partial`, SC `test_two_causes_are_split_with_an_explicit_residual` |
| K9 | Four outcome labels | `p2/verdicts.py`, `secant_court/court.py` | `tests/p2/`, SC `test_package_has_every_required_field` |
| K10 | Sales-spike false-alarm check (never on a value mismatch or an abnormal row) | `p2/`, `secant_court/court.py` (spike_pending) | `tests/p2/test_p2.py::test_p2_healthy_sales_spike_no_corruption`, SC `test_a_real_spike_with_one_odd_table_is_still_a_false_alarm` |
| K11 | Independent reference decides false alarms; history fallback without a ledger, never HIGH | `schemas/incident_bundle.py` (`reference`), `agent/observe.py`, `secant_court/court.py` | M `test_low_severity_alone_is_not_a_false_alarm`, SC `test_without_a_ledger_secant_uses_history_and_never_answers_high` |
| K12 | Two model roles, not seven agents | `dual_llm/` | `tests/test_injection.py` |
| K13 | Read-only proxy, refused writes logged; SQL comments stripped; read-only git reader | `tools/readonly_proxy.py`, `secant_court/court.py`, `secant_court/gitread.py` | `tests/test_readonly.py`, SC `test_snapshot_is_read_only`, SC `test_write_queries_are_refused_and_logged`, SC `test_git_reader_refuses_writes` |
| K14 | Human gate, hard stop; decision bound to the plan hash | `agent/gate.py` (`record_decision`), `agent/decide.py`, `secant_court/gate.py` | `tests/test_gate.py`, M `test_gate_refuses_a_stale_plan_and_never_applies`, SC `test_gate_binds_plan_hash_and_has_no_applied_state` |
| K15 | YAML playbooks + fallback; family vocabulary; signature grouping | `playbooks/`, `secant_court/playbooks/` | `tests/test_playbooks.py`, `tests/test_observe_generic.py`, SC `test_new_playbook_is_picked_up`, SC `test_family_vocabulary_links_a_credential_change_to_an_auth_error` |
| K16 | Four outputs per incident; trace hash-chained | `telemetry/trace_writer.py`, `agent/graph.py` (`chain_steps`), `report/` | M `test_trace_is_hash_chained`, SC `test_trace_is_hash_chained`, `outputs/*/` |
| K17 | Level 2 remedy slot: minimal diff, risk, validation, rollback, PROPOSED_NOT_APPLIED | `agent/court.py` (`remediation`), `secant_court/remedy.py`, `agent/graph.py` | SC `test_level2_sql_patch_validates_on_copy` |
| K18 | One pinned model, temperature 0, seed; prompts hashed | `config/model_config.yaml`, `dual_llm/llm_client.py` (`resolved_model`), `telemetry/usage_tracker.py` | M `test_runs_are_repeatable_ids_do_not_change`, SC `test_same_answer_every_run` |
| K19 | Trap bundles vs baselines; Forge; Court-off and model baselines | `bundles/`, `secant_court/forge.py`, `secant_court/bench.py`, `bench/baselines.py` | `tests/test_regressions.py`, SC `test_real_outage_scenarios_build` |

## GREEN: added (19)

| # | Item | Files | Tests |
|---|---|---|---|
| A1 | The Court: suspect census, code tests, only a pass names a cause; wired into every package | `secant_court/court.py`, `agent/court.py`, `agent/graph.py` (`merge_court`), `tools/adapter.py` | SC `test_each_class_finds_its_cause`, M `test_every_package_carries_the_court_verdict_and_a_plan_hash`, M `test_adapter_writes_a_court_bundle_and_lists_its_assumptions` |
| A2 | T1 timing + 120 s clock skew | `secant_court/court.py` | SC `test_a_change_just_after_the_alert_is_not_cleared_on_timing_alone`, SC `test_malformed_records_and_mixed_clocks_do_not_crash` |
| A3 | T2 lineage | `secant_court/court.py` | SC `test_each_class_finds_its_cause` |
| A4 | T3 healthy output (+ seasonal check, stable-table 1e-6 rule) | `secant_court/court.py` | SC `test_seasonal_check_catches_a_weekday_drop_that_min_max_misses` |
| A5 | T3n novelty | `secant_court/court.py` | SC `test_each_class_finds_its_cause` |
| A6 | T4 siblings | `secant_court/court.py` | SC `test_each_class_finds_its_cause` |
| A7 | T6 precedent | `secant_court/court.py` | SC `test_each_class_finds_its_cause` |
| A8 | T7 input symptom, T7u upstream writer, T7c place of the change without history | `secant_court/court.py` | SC `test_upstream_writer_of_a_bad_input_is_named_when_nothing_else_survives`, SC `test_without_change_history_the_place_of_the_change_is_named` |
| A9 | LINK + quote rule; masked secrets never link | `secant_court/court.py` | SC `test_misleading_commit_that_quotes_a_future_error_is_not_a_mechanism`, SC `test_a_masked_credential_does_not_link_a_change_to_an_auth_error` |
| A10 | Earned confidence and caps; the team score can never exceed the Court's band | `secant_court/court.py`, `agent/graph.py` (`merge_court`) | SC `test_weak_evidence_is_never_high`, M `test_court_caps_the_team_pipeline_band_when_no_test_supports_it` |
| A11 | Calibration map (blind Brier 0.152 → 0.059) | `secant_court/calibrate.py`, `secant_court/calibration.json` | shown as `calibrated_p` in every package |
| A12 | Hidden-instruction decoding (look-alikes, zero-width, base64, split lines) in both guards | `guardrails/injection_guard.py`, `secant_court/court.py` (`_views`) | SC `test_hidden_instructions_are_found_in_any_disguise`, SC `test_instructions_in_commits_tickets_and_source_data_are_flagged`, `tests/test_injection.py` |
| A13 | Hold what evidence does not settle (untestable, plausible) | `secant_court/court.py` | SC `test_hypothesis_states_use_the_teams_vocabulary` |
| A14 | Alert grouping, severity, SLA, blast radius | `secant_court/court.py` | SC `test_alert_storm_grouped`, SC `test_sla_reported` |
| A15 | Replay scope in every package | `secant_court/court.py` (`replay_scope`) | SC `test_package_has_every_required_field` |
| A16 | Real-outage waves (57 rebuilt from 116 studied) | `secant_court/forge.py` (`REAL` … `REAL7`) | SC `test_real_outage_scenarios_build` |
| A17 | Red team (20 attack kinds) | `secant_court/redteam.py` | `python -m secant_court.redteam --n 2 --seed 83` |
| A18 | Blind runs + freezing rules; random mixes | `secant_court/bench.py`, `secant_court/mix.py` | first-run results kept in the project's results folder |
| A19 | Statistics (Wilson, McNemar, cluster bootstrap) | dossier appendix A0/A2; `secant_court/bench.py` output | — |

Also added for the merge: metric contract for P2 (`p2/contracts/revenue.yaml`, `p2/contract.py`; Rule 3), evidence-only
hypothesis checks (`harness/checks.py`, `hypothesis_checks` in each playbook), one-command run (`scripts/run_all.sh`, `Dockerfile`,
`docker-compose.yml`), generated usage declaration (`scripts/usage_declaration.py`), lazy `httpx` import.

## RED: removed or replaced (9)

| # | Item | In the team repo? | What happened | Files | Tests |
|---|---|---|---|---|---|
| R1 | Seven separate agents | No (the repo already has two model roles) | Nothing to remove | — | — |
| R2 | Keyword verdicts ('upstream', 'schema', 'commit', 'quota', 'key' in the hypothesis text decided the verdict; 'tier' commit shortcut; placeholder-token match) | Yes, `harness/checks.py` | **Removed.** Each hypothesis now names an evidence check; with none, the Court decides | `harness/checks.py`, `playbooks/*.yaml`, `schemas/evidence.py` (`check`) | M `test_removed_parts_stay_removed`, `tests/test_regressions.py::test_unrelated_upstream_schema_not_confirmed` |
| R3 | Confidence score C as the decision number | Yes, `guardrails/uncertainty_checker.py` | **Replaced as the decision.** C still runs and feeds the gate, but its band can never exceed the Court's | `agent/graph.py` (`merge_court`) | M `test_court_caps_the_team_pipeline_band_when_no_test_supports_it` |
| R4 | Separate playbook 10 for silent errors | Yes, `playbooks/10_silent_data_corruption.yaml` | **Removed.** Silent errors route to 08 data quality; the Court tests them in every class | `playbooks/08_data_quality_source_condition.yaml` | `tests/test_playbooks.py` (count 10), `tests/test_observe_generic.py`, M `test_removed_parts_stay_removed` |
| R5 | Plan auditor | Yes, `harness/plan_auditor.py` | **Kept, reclassified to BLUE.** It works in the team pipeline and costs nothing; the Court's own test order stays fixed code | `harness/plan_auditor.py` | M `test_plan_auditor_records_every_tool_call_in_the_trace` |
| R6 | Manifest-lock startup refusal | Yes, `harness/manifest_lock.py` | **Kept, reclassified to BLUE.** The team repo has the tool-descriptor file it needs | `harness/manifest_lock.py`, `tools/tools_manifest.lock.json` | `tests/test_harness.py::test_manifest_lock_passes_and_detects_drift`, bundle `sample_08_manifest_drift` |
| R7 | FastAPI decision server | No | Nothing to remove; the gate is a command (`python -m agent.decide`) | — | — |
| R8 | Repair actions on live data | No | Nothing to remove; fixes are `PROPOSED_NOT_APPLIED` | `secant_court/remedy.py` | SC `test_gate_binds_plan_hash_and_has_no_applied_state` |
| R9 | Speech input, payments, witness framing | No | Nothing to remove | — | — |

Also removed from the team code (defects found in the repo review, not dossier items):
- False alarm decided by `severity == "INFO"` alone → now needs the reference or a recorded recovery (`agent/observe.py`; M `test_low_severity_alone_is_not_a_false_alarm`).
- Random `uuid4` package and trace ids → hashes of the bundle and the plan (`agent/gate.py`, `agent/graph.py`; M `test_runs_are_repeatable_ids_do_not_change`).
- Hard-coded table names in `p2/` → metric contract (`tests/p2/`, M `test_engine_code_names_no_tables`).
- Three model names (config, code, usage doc) → one setting; the usage doc is generated from the run.
- `remediation_recommendation` always `null` → the Court's proposed fix, labelled `PROPOSED_NOT_APPLIED`.

## FAQ additions (Dec 23, after the organisers' FAQ v1.0)

| FAQ | Change | Files | Tests |
|---|---|---|---|
| Q59, Q60 | Package carries all 12 Level 1 items and all 8 Level 2 items; the initial signal is in the package; the fix has a justification and a fixed `PROPOSED_NOT_APPLIED` status | `agent/court.py`, `agent/graph.py`, `schemas/approval_package.py` | `tests/test_faq.py` (q59, q60) |
| Q48 | `court.evidence_status`: available, unavailable, assumed, confirmed, cleared | `agent/court.py` | `test_q48_...` |
| Q78 | Usage adds model invocations sent, CPU seconds, peak memory, outside services, Court read queries | `telemetry/usage_tracker.py`, `dual_llm/llm_client.py`, `scripts/usage_declaration.py` | `test_q78_...` |
| Q17, Q23 | Free-text input: `python -m agent --bundle <evidence> --text "..."` | `agent/freetext.py`, `agent/__main__.py` | `test_q23_...` |
| Q27, Q58 | The agent never imports the generator or reads answer keys | — | `test_q27_q58_...` |
| Q56 | Text sent to a model is masked first | `tools/readonly_proxy.py` (existing) | `test_q56_...` |
| Q63, Q71, Q72, Q73 | Output schema doc and JSON Schemas; README sections; design document updated for the Court; original vs reused table; class-adding guide covers both playbooks | `docs/output_schema.md`, `docs/schemas/`, `README.md`, `docs/design_document.md`, `docs/adding_a_failure_class.md`, `docs/faq_compliance.md` | — |
