# How the checks were run
- Version: public main eca814e plus the 44 patches in secant-round3b.zip, in /root/w/repo. The scripts hold that path: change it to yours.
- Python with Secant's own listed packages (requirements-dev.txt), in a separate environment. Nothing else was installed.
- Outages: the builder's own recordings in SECANT_RESEARCH/breaking_kit/round4/base and round3b/base, with new change lists.
- Data pipelines: `python -m bench.suite build --out dw --seed 77101 --n 2 --groups classes,false_alarms` (44 fresh incidents), then
  ledger_checks.py, note.py, dw2.py late | misc | kind, ctl.py rule | rowsonly | chain, last.py.
- build.py wrote the text that was sent; scan.py checked it.
