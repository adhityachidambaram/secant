# Adding a failure class

A failure class is one YAML file. No Python code changes.

## Steps

1. Copy a file in `playbooks/` to `playbooks/<number>_<name>.yaml` and edit it. When Secant meets an error it does not know, it writes a first draft into the package (`draft_playbook`): start from that.
2. Run `python -m pytest tests/test_playbooks.py -q`. A wrong field name or a broken pattern stops here.
3. Add an example: a folder in `bundles/`, or a new case in `bench/scenarios/`.
4. Run `python -m agent.run_suite`. The new class must show up, and the older ones must not change.

## What goes in the file

The file has two parts. The first one routes the alert and plans the reading. The second one, `court:`, is what the tests need to know.

| Field | Meaning |
|---|---|
| `vocabulary`, `detection_signals` | Generic words that send an alert to this class |
| `initial_hypotheses`, `investigation_steps`, `falsification_checks` | What to read, and what would prove the class wrong |
| `court.domain` | The label in the package |
| `court.family`, `court.patterns` | A short name for the error family, and regular expressions for its errors |
| `court.shared_by` | `region`, `api`, `account` or empty. When several failing jobs share it, the shared dependency becomes a suspect |
| `court.suspect_kinds` | Kinds of change that belong to this class: `sql`, `schema`, `config`, ... |
| `court.fixes` | Kinds of fix that may be proposed at Level 2 |
| `court.validate` | How a person checks that the fix worked |
| `court.link_words` | Words that tie a change to an error of this family |
| `court.gives`, `court.takes` | Optional. A change that only gives what the error says is missing (a role that was added) cannot have caused it |

## Rules

- Only general platform knowledge. Never an incident id, a table name or an expected answer: `tests/test_no_hardcoding.py` checks this.
- A pattern describes a family of errors, not the text of one incident.
- A class without a playbook still works. Errors are grouped by their own wording, the fallback playbook plans the reading, and the replays do not depend on the class at all.
