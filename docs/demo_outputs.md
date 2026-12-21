# Secant Verification Outputs

## 1. Pytest (17/17)
``text
============================= test session starts =============================
platform win32 -- Python 3.13.2, pytest-8.4.2, pluggy-1.7.0 -- C:\Users\adhit\.gemini\antigravity\scratch\secant\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\adhit\.gemini\antigravity\scratch\secant
configfile: pytest.ini
testpaths: tests
plugins: anyio-4.16.0
collecting ... collected 17 items

tests/test_citations.py::test_proof_carrying_claims_inject_verbatim_and_fail_closed PASSED [  5%]
tests/test_evidence_removal.py::test_evidence_removal_drops_confidence_and_reports_undetermined PASSED [ 11%]
tests/test_gate.py::test_closure_gate_blocks_open_hypotheses_and_uninspected_nodes PASSED [ 17%]
tests/test_harness.py::test_manifest_lock_passes_and_detects_drift PASSED [ 23%]
tests/test_harness.py::test_cycle_detector_and_stagnation PASSED         [ 29%]
tests/test_injection.py::test_injection_guard_flags_malicious_text PASSED [ 35%]
tests/test_injection.py::test_injection_guard_allows_benign_logs PASSED  [ 41%]
tests/test_no_hardcoding.py::test_no_hardcoded_bundle_ids_in_core_modules PASSED [ 47%]
tests/test_playbooks.py::test_all_playbooks_validate_against_schema PASSED [ 52%]
tests/test_readonly.py::test_readonly_blocks_write_verbs PASSED          [ 58%]
tests/test_readonly.py::test_readonly_allows_read_verbs_and_isolates_failures PASSED [ 64%]
tests/test_readonly.py::test_lineage_edn_backtracking PASSED             [ 70%]
tests/test_redaction.py::test_correlation_preserving_redaction PASSED    [ 76%]
tests/test_schemas.py::test_config_files_load_cleanly PASSED             [ 82%]
tests/test_schemas.py::test_incident_bundle_and_approval_package_schemas PASSED [ 88%]
tests/test_schemas.py::test_playbook_and_evidence_schemas PASSED         [ 94%]
tests/test_uncertainty.py::test_confidence_formula_and_caps PASSED       [100%]

============================= 17 passed in 0.38s ==============================
`` 

## 2. Live Read-Only SQLite Demo
``text
[LIVE DEMO] gate=pending_human_approval edn=raw_orders conf=0.75
`` 

## 3. 8-Bundle Suite
``text
[SUITE] Completed 8 bundles -> outputs/suite_summary.json
`` 

## 4. Zero-Token Replay
``text
[REPLAY] trace_id=trace-2b948617 bundle_id=sample_01_upstream_schema
[REPLAY] steps=6 audit_entries=3 tokens=0
  [01] observe: classified:02_schema_contract_change (evidence=[])
  [02] route: loaded_playbook:02_schema_contract_change (evidence=[])
  [03] investigate: executed:get_lineage (evidence=['ev-001'])
  [04] investigate: executed:get_metadata (evidence=['ev-002'])
  [05] investigate: executed:fetch_git_diffs (evidence=['ev-003'])
  [06] gate: halted:pending_human_approval (evidence=[])
``
