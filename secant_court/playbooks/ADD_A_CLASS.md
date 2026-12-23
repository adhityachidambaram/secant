# Adding a failure class without touching the agent

1. Copy any playbook to `playbooks/NN_name.yaml`.
2. Set `domain`, `family`, `patterns` (error families, never one incident's text), `shared_by`,
   `suspect_kinds`, `fixes` and `validate`.
3. Add a Forge recipe that breaks the platform this new way (`forge.py`, one `elif klass == ...` branch),
   and its name to `CLASSES`.
4. Run `pytest -q` and `python -m secant_court.bench --n 10 --seed <new>`; the per-class line must
   show the new class, and every older class must keep its score.

`tests/test_court.py::test_new_playbook_is_picked_up` shows step 1 and 2 working: a new family is
recognised and grouped without a code change. An unseen class with no playbook still works through the
generic fallback: errors are grouped by their own signature when they name a shared dependency.
