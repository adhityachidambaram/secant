# Checks run on round 7 (a7b515a)
Paths point to /root/w (repo7 = f62ff8f plus the 72 patches of secant-round7.zip). The scripts of ../../5892c40/repro were run again with only the paths changed.
- make_push.py --incidents <dir> --out <cases> --code <version>, then honest_run.py <version> <cases>: U1 (cancel_most, cancel_selfgap), and the honest days noise_cols and
  rare_part. Incidents as in 35c16ef/repro/README.md (seed 77101).
- w_hist.py <version>: the same cases with ten earlier days in place of three.
- w_probe.py probe: a harmless change 5, 20 and 60 seconds after the start. w_key.py key: a caller's wrong key beside a harmless change at the refusing service.
- tried_in_a_copy.patch: shows that U1 can be caught. A sketch, not a reviewed fix.
