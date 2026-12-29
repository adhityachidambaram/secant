# The marking question, used the same way for every version

- **Never changed:** everything above "VERSION BLOCK" (FIXED in make_question.py) and the three files in the slots: README.md, docs/benchmarks.md, secant_court/court.py of the public repository at its newest public commit.
- **New for every version, by the same recipe:** version line; what it adds to the public version; unit tests; fresh outages by group, weakest first; real systems; warehouse days; known open faults; the same three functions (`_which_change`, `parts_disagree`, `false_alarm`) as they are now. If the version changes README.md or docs/benchmarks.md, the new results text goes in too, since the slots show the old one.
- **Asked twice** of each, both marks and the range kept, never the better one alone. No earlier mark, no wished mark, nothing from the hidden exam or the audit, weak results never left out.
- question-<commit>.txt is what was sent. sha256 for a7b515a: a884fe851d5fb12be4e8603b59a6800cdc494e892076875b6f857f15c2626b0f. One round of four runs cost 45.04 credits.
