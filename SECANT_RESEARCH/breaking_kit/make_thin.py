"""Phase 4 of the master brief, the low end of the poor-data curve (examiner report 6: 15, 14, 11 and 3 of 30 right at 100, 50, 25, 10 percent).

From each case folder made by make_cases.py (deploy variants left out), writes copies that keep a share of the evidence, drawn at random:
whole traces (a request is kept with all its spans or not at all), log lines, and reading times (every reading of a kept time stays).
The alert and the answer key are kept as they are.

  python make_thin.py --cases /tmp/c6 --out /tmp/thin6 --keep 50 25 10
"""
from __future__ import annotations

import argparse
import json
import random
import re
import shutil
from pathlib import Path


def thin_otlp(text: str, keep: float, rng: random.Random) -> str:
    data = json.loads(text)
    traces: set[str] = set()
    for rs in data.get("resourceSpans", []):
        for ss in rs.get("scopeSpans", []):
            traces |= {s.get("traceId") for s in ss.get("spans", [])}
    kept = {t for t in sorted(t for t in traces if t) if rng.random() < keep}
    for rs in data.get("resourceSpans", []):
        for ss in rs.get("scopeSpans", []):
            ss["spans"] = [s for s in ss.get("spans", []) if s.get("traceId") in kept]
    return json.dumps(data)


def thin_lines(text: str, keep: float, rng: random.Random) -> str:
    return "".join(line + "\n" for line in text.splitlines() if line.strip() and rng.random() < keep)


def thin_prom(text: str, keep: float, rng: random.Random) -> str:
    """Prometheus text with a time on each sample: keep every sample of a kept time."""
    times = sorted({m.group(1) for m in re.finditer(r"\s(\d{10,})\s*$", text, re.M)})
    kept = {t for t in times if rng.random() < keep}
    out = []
    for line in text.splitlines():
        m = re.search(r"\s(\d{10,})\s*$", line)
        if line.startswith("#") or not m or m.group(1) in kept:
            out.append(line)
    return "\n".join(out) + "\n"


def thin_csv(text: str, keep: float, rng: random.Random) -> str:
    head, *rows = text.splitlines()
    return "\n".join([head, *(r for r in rows if rng.random() < keep)]) + "\n"


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--cases", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--keep", type=int, nargs="+", default=[50, 25, 10])
    x = a.parse_args()
    shutil.rmtree(x.out, ignore_errors=True)
    x.out.mkdir(parents=True)
    made = 0
    for folder in sorted(p for p in x.cases.iterdir() if "__dep_" not in p.name and (p / "expected.json").exists()):
        for keep in x.keep:
            rng = random.Random(f"{folder.name}:{keep}")
            out = x.out / f"{folder.name}__keep{keep}"
            shutil.copytree(folder, out)
            for f in out.iterdir():
                if f.name in ("expected.json",) or "alert" in f.name:
                    continue
                text = f.read_text(encoding="utf-8", errors="replace")
                share = keep / 100
                if f.suffix == ".json" and "resourceSpans" in text[:2000]:
                    f.write_text(thin_otlp(text, share, rng), encoding="utf-8")
                elif f.suffix == ".jsonl":
                    f.write_text(thin_lines(text, share, rng), encoding="utf-8")
                elif f.suffix == ".prom":
                    f.write_text(thin_prom(text, share, rng), encoding="utf-8")
                elif f.suffix == ".csv":
                    f.write_text(thin_csv(text, share, rng), encoding="utf-8")
            e = json.loads((out / "expected.json").read_text(encoding="utf-8"))
            e["case"], e["thin"] = out.name, keep
            (out / "expected.json").write_text(json.dumps(e, indent=1), encoding="utf-8")
            made += 1
    print(made, "cases in", x.out)


if __name__ == "__main__":
    main()
