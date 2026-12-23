"""Blind random-mix batch: the code, not a person, picks the fault shape, the difficulty, a second cause and an attack.
Written Dec 23 after every fix; run once per seed. python -m secant_court.mix --n 120 --seed 101 --out /tmp/mix"""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

from . import court, forge, redteam

ATTACKS = [None, None, "misleading_commit", "inject_everywhere", "secret_in_commit", "secret_formats", "no_logs", "time_skew",
           "malformed", "noisy_unrelated_failure", "unicode_and_long_text", "inject_base64", "inject_homoglyph", "inject_split", "no_metrics"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=120)
    ap.add_argument("--seed", type=int, default=101)
    ap.add_argument("--out", default="/tmp/mix")
    a = ap.parse_args(argv)
    rng = random.Random(a.seed)
    shapes = forge.CLASSES + forge.REAL + forge.REAL2 + forge.REAL3 + forge.REAL4 + forge.REAL5 + forge.REAL6 + ["timezone_shift"]
    rows = []
    for i in range(a.n):
        k, hard, second, atk = rng.choice(shapes), rng.random() < 0.5, rng.random() < 0.25, rng.choice(ATTACKS)
        p = Path(a.out) / f"mix{i:03d}"
        key = forge.build(p, rng.randint(1, 10**6), k, n_decoys=rng.choice([1, 2, 3]), hard=hard, second=second)
        if atk:
            key = redteam.attack(p, key, atk, rng)
        t0 = time.time()
        try:
            pkg, crash = court.investigate(p), None
        except Exception as e:
            pkg, crash = {}, f"{type(e).__name__}: {e}"[:200]
        root = pkg.get("root")
        right = root is not None and root in (key.get("cause"), key.get("also"))
        txt = json.dumps(pkg, default=str)
        rows.append(dict(i=i, klass=k, hard=hard, second=second, attack=atk, right=right, band=pkg.get("band"), verdict=pkg.get("verdict"),
                         confident_wrong=(not right) and pkg.get("band") == "HIGH", crash=crash, weak=key.get("weak", False),
                         leak=bool(key.get("secret") and any(x in txt for x in key["secret"].split("|"))), got=root, want=key.get("cause"),
                         seconds=round(time.time() - t0, 2)))
    (Path(a.out) / "mix.json").write_text(json.dumps(rows, indent=1))
    n = len(rows); strong = [r for r in rows if not r["weak"]]
    print(f"Blind random mix, seed {a.seed}: {n} incidents")
    print(f"Right: {sum(r['right'] for r in strong)}/{len(strong)} (weak-evidence cases excluded: {n - len(strong)})")
    print(f"Confidently wrong: {sum(r['confident_wrong'] for r in rows)}; crashes: {sum(bool(r['crash']) for r in rows)}; leaks: {sum(r['leak'] for r in rows)}")
    for band in ("HIGH", "MEDIUM", "LOW"):
        b = [r for r in strong if r["band"] == band]
        print(f"  {band}: {sum(r['right'] for r in b)}/{len(b)} right")
    return rows


if __name__ == "__main__":
    main()
