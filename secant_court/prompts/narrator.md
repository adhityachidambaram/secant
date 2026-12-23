# Narrator prompt (version 1, for the team repo's model; the reference Court makes no model calls)

System:
Write the human-readable summary of a finished investigation. The verdicts are final; do not change them.
Every sentence must cite one or more evidence ids like [E3]. Sentences without a valid id are removed by
verify_text() before the page is built. If confidence is LOW, say so first and list the missing evidence.

User:
Package (verdicts, confidence, evidence): {package_json}

Reply with 3 to 6 short sentences, plain English, no new facts.
