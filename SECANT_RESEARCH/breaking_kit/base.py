"""Record the plain faults that make_cases.py damages: one testbed recording per kind, with seeds of this kit's own (31001 on).

python SECANT_RESEARCH/breaking_kit/base.py [--together 4]
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "reconstructed_incidents/testbed"))
import many  # noqa: E402

many.OUT = HERE / "base"
KINDS = ("slow", "bug", "refuses", "lock", "crashes", "memory_leak", "slow_wire", "cpu_burn", "wrong_key", "nothing", "nothing")


def main() -> None:
    """One recording per call (`--kind K --seed S --port P`), or all of them, each in a process of its own with a time limit and two tries:
    a testbed system now and then never finishes starting, and such a try is thrown away."""
    a = argparse.ArgumentParser()
    a.add_argument("--kind")
    a.add_argument("--seed", type=int)
    a.add_argument("--port", type=int, default=44000)
    a.add_argument("--out", default="base")
    a.add_argument("--first", type=int, default=31001)
    x = a.parse_args()
    many.OUT = HERE / x.out
    many.OUT.mkdir(exist_ok=True)
    if x.kind:
        print(many.one(x.kind, x.seed, x.port), flush=True)
        return
    for i, kind in enumerate(KINDS):
        for attempt in range(2):
            if (many.OUT / f"s{x.first + i}_{kind}" / "truth.json").exists():
                break
            try:
                subprocess.run([sys.executable, "-B", __file__, "--kind", kind, "--seed", str(x.first + i), "--out", x.out, "--first", str(x.first), "--port", str(44040 + 40 * (2 * i + attempt))], timeout=150, check=False)
            except subprocess.TimeoutExpired:
                subprocess.run(["pkill", "-f", f"testbed/node.py .* {x.first + i}$"], check=False)
                print(f"s{x.first + i}_{kind}: did not finish, tried again", flush=True)

if __name__ == "__main__":
    main()
