# The organisers' FAQ, answer by answer

Source: "Shaastra 2027 Self-Healing Platform Hackathon, Technical Clarifications and FAQ", version 1.0, December 2026.
Each row names where Secant meets the answer and the test or file that shows it. `F` = `tests/test_faq.py`, `M` = `tests/test_merge.py`, `SC` = `tests/test_secant_court.py`.

| FAQ | What it asks | Where in Secant | Shown by |
|---|---|---|---|
| Q2, Q5, Q54, Q55 | Recommend only; never apply, even after approval | Fix labelled `PROPOSED_NOT_APPLIED`; gate records approve, reject or send back; no code path applies anything | F `test_q60_level2_fields_and_not_applied_label`, M `test_gate_refuses_a_stale_plan_and_never_applies` |
| Q3, Q59 | Level 1 output, 12 items | Approval package + `court` block + trace | F `test_q59_level1_output_has_all_twelve_items` |
| Q4, Q60 | Level 2 output, 8 items | `remediation_recommendation` with file, change, justification, risks, blast radius, validation, rollback; plan hash | F `test_q60_level2_fields_and_not_applied_label` |
| Q7, Q11, Q12, Q15 | A representative platform, local is fine | Simulated platform: jobs, runs, changes, logs, metrics, ledger, DuckDB snapshot; Docker | `secant_court/forge.py`, `Dockerfile` |
| Q16, Q17, Q23 | Many signal types; free text allowed but evidence must still be retrieved | Bundle JSON, Court folder, or `--text` plus evidence bundle | F `test_q23_free_text_starts_an_investigation_that_still_retrieves_evidence` |
| Q18, Q63 | Document the input and output schema | `docs/output_schema.md`, `docs/schemas/*.schema.json` | `scripts/output_schema.py` |
| Q19, Q20, Q38 | Retrieve evidence; do not hand everything to a model | The Court runs read-only queries suspect by suspect; the one-call model is only a baseline | `bench/baselines.py`, Court `usage.read_queries` |
| Q21, Q26, Q75 | Own scenarios; distinct ones; unseen ones at judging | 9 classes, 57 real-outage shapes in 7 waves, held-out class, blind waves 6 and 7, random mixes | `secant_court/bench.py`, results in the dossier |
| Q24 | Group related alerts; tell duplicates from separate failures | Alert grouping and storms | SC `test_alert_storm_grouped` |
| Q25, Q29 | 9 classes plus unseen ones; documented way to add a class | `playbooks/`, `secant_court/playbooks/`, fallback, `docs/adding_a_failure_class.md` | SC `test_new_playbook_is_picked_up`, SC `test_unseen_failure_gets_a_draft_playbook_that_is_not_loaded` |
| Q27, Q58 | Failure generator separate from the agent | Forge writes the answer key beside the bundle; the agent never imports Forge or reads keys | F `test_q27_q58_failure_generator_and_answer_keys_stay_out_of_the_agent` |
| Q28, Q75 | Playbooks yes; incident-specific answers no | No ids, table names or error strings in engine code | `tests/test_no_hardcoding.py`, M `test_engine_code_names_no_tables` |
| Q30 | False alarms with evidence | Ledger within 0.5% or recorded recovery; spike check | M `test_low_severity_alone_is_not_a_false_alarm`, SC `test_false_alarm` |
| Q31 to Q40 | Any model or none; justify it; a chatbot is not enough | No model needed for verdicts; optional planner and extractor; choice argued in the design document | `config/model_config.yaml`, `docs/usage_declaration.md` |
| Q41, Q42 | What, where, why, how it spread, what was hit, evidence, confidence | `root_summary`, `causal_chain`, `blast_radius`, `claims` with evidence ids, `band` and `calibrated_p` | SC `test_claims_are_rendered_from_evidence_and_fail_closed` |
| Q43, Q48 | Say what is missing; keep available, unavailable, assumed and confirmed apart | `missing_evidence`; `court.evidence_status` | F `test_q48_evidence_status_keeps_available_missing_assumed_and_confirmed_apart` |
| Q44 | Several hypotheses; revisit; do not stop at the first error | Every suspect tested; rivals kept open; loop-back | SC `test_hypothesis_states_use_the_teams_vocabulary`, SC `test_closure_gate_blocks_high_when_the_path_is_not_inspected` |
| Q45, Q46 | Dependencies, blast radius, severity with reasons | `blast_radius`, `causal_chain`, `severity.reason` with SLA | SC `test_sla_reported` |
| Q47 | Auditable trace with steps, tools, evidence, hypotheses, loops | Hash-chained trace, tool audit log, Court trace | M `test_trace_is_hash_chained`, M `test_plan_auditor_records_every_tool_call_in_the_trace` |
| Q49 | Confidence reflects evidence; high without evidence is not enough | Earned confidence, caps for missing evidence, calibration | SC `test_weak_evidence_is_never_high` |
| Q50 to Q53 | Read-only, least privilege, repo read-only | Read-only proxy; snapshot opened read-only; git reader refuses writes | `tests/test_readonly.py`, SC `test_write_queries_are_refused_and_logged`, SC `test_git_reader_refuses_writes` |
| Q56 | Mask secrets; send nothing sensitive outside | Masking before any model; usage lists outside services | `tests/test_redaction.py`, F `test_q56_text_sent_to_a_model_is_masked_first` |
| Q57 | Treat evidence as data; flag planted instructions in the trace | Decoded injection scan; flags in package and trace | `tests/test_injection.py`, SC `test_hidden_instructions_are_found_in_any_disguise` |
| Q61, Q62 | Human-readable and machine-readable output | `approval_package.json` and `.html` | `outputs/` |
| Q64, Q65 | Recorded demo plus live demo of the whole flow | Demo script in the dossier; `scripts/run_all.sh` | team, Dec 24 |
| Q66 | Level 1 presentation, 12 topics | Not in this repo | team, Dec 24 |
| Q68 | 8 deliverables | Presentation and video: team. Code, README, sample inputs, outputs, usage declaration: here. Design document: `docs/design_document.md`, keep to 4 pages | this table |
| Q71 | README contents | README section "Running and reading Secant" | README |
| Q72 | Design document, at most 4 pages | `docs/design_document.md`; update for the merge before export | team |
| Q73, Q80 | Original work told apart from reused parts | README "Original work and what we reused"; `THIRD_PARTY.md` | README |
| Q76 | Bigger is not better | Deterministic Court; no model needed | design document |
| Q78 | Report time, model calls, tool calls, tokens, compute, outside services | `usage.json` and `docs/usage_declaration.md` | F `test_q78_usage_reports_time_model_calls_tools_tokens_compute_and_services` |
| Q79 | Judges may change inputs and inspect code | Any bundle or Court folder runs with one command; generator makes new cases on demand | README "Run" |
| Q85 | 10 principles | All of the above | this table |
