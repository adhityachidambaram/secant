# Playbooks

One file per failure class. The Court reads every `*.yaml` here at start-up; nothing about a class is
written in the Python code. A playbook holds only generic platform knowledge (error families, which
shared dependency a family points at, the fix types allowed), never an incident id, a table name or
an expected answer.

Fields:
- `domain`: the label printed in the package, numbered as in the problem statement.
- `family`: a short name for the error family, and `patterns`: regular expressions for it.
- `shared_by`: `region`, `api`, `account` or empty. When two or more failing jobs share that attribute
  and the same family, the Court opens one shared suspect for it (tested by T4 siblings).
- `suspect_kinds`: change kinds that map to this domain (`schema`, `sql`, `config`, ...).
- `fixes`: the fix types Level 2 may propose (code, config, infra, permission, data correction, wait, escalate).
- `validate`: how a fix is validated (the Court test that convicted the cause is rerun on a read-only copy).

See ADD_A_CLASS.md for adding a class.
