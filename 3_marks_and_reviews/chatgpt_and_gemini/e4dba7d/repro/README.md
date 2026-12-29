# Checks run on round 4 (e4dba7d)
Paths inside point to /root/w (repo4 = eca814e plus the 52 patches of secant-round4.zip; o4 = output; dw = `bench.suite build --seed 77101 --n 2 --groups classes,false_alarms`).
The first round of checks is the unchanged set in ../../2e70cb9/repro/, with only the code path changed.
- v_out.py f1 | f1v | f2 | echo: late changes, a fix 5 minutes after, a rival release, a chance word. Needs outage_checks.py from ../../2e70cb9/repro/ beside it.
- v_echo2.py f0: the F2 pairs and four everyday changes, with old and new values recorded.
- v_late.py a | b: a guilty edit logged late with other data changes; an innocent edit after the run.
- v_both.py: quiet-day faults with both reasons to doubt the ledger (run ledger_checks.py first).
- v_place.py: outage_checks3.py with assemble.py `_set_aside_unplaced` switched off.
