# Adding a New Failure Class to Secant

Secant is framework-driven: adding a new failure class requires **no changes** to `agent/`, `harness/`, `claims/`, or `dual_llm/`.

1. **Create a YAML Playbook** in `playbooks/<NN>_<class_name>.yaml` conforming to `schemas/playbook_schema.py`:
   - `class_id`, `name`, `description`
   - `min_independent_sources` (default `2`)
   - `detection_signals`, `initial_hypotheses`, `investigation_steps`, `falsification_checks`
2. **Validate** with `pytest tests/test_playbooks.py`.
3. **Add a Synthetic Bundle** in `bundles/` and run `python -m agent.run_suite`.
