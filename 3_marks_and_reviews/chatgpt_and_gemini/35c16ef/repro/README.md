# Checks run on round 5 (35c16ef)
Paths point to /root/w (repo5 = eca814e plus the 57 patches of secant-round5.zip). The scripts of ../../2e70cb9/repro and ../../e4dba7d/repro were run
again with only the paths changed.
- v_num2.py f0, v_num.py f0: a chance number, with and without the guilty change. Need v_out.py (e4dba7d/repro) and outage_checks.py (2e70cb9/repro).
- make_honest.py, honest_run.py: the builder's make_h24.py changed to write honest unusual days. Incidents: `bench.suite build --seed 77101 --n 2`
  and `--seed 881 --n 8 --groups false_alarms`. `make_honest.py --incidents <dir> --out <cases> --code <version>`, then `honest_run.py <version> <cases>`.
