"""How well Secant reads single log lines, measured on lines that others have labelled.

  same kind of line   Loghub-2.0 gives every line its template. Secant treats two lines as one kind when their text is equal after everything that varies is taken out
  a line of trouble   BGL marks the lines that its operators count as alerts. Secant decides by level and words, and this shows how often both agree

Learning: Apache and Hadoop, and the first half of BGL in time. Test: OpenStack and Zookeeper, and the second half of BGL.
python SECANT_RESEARCH/benchmarking/log_reading.py learn|test"""
from __future__ import annotations

import csv
import io
import json
import sys
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent))

from secant_court.said import reports_trouble, shape  # noqa: E402

RAW = ROOT / "raw_datasets/logs"
PARTS = dict(learn=("Apache", "Hadoop"), test=("OpenStack", "Zookeeper"))
HALF, EVERY = 2_373_981, 20  # lines in one half of BGL, and which of them are read


def kinds(name: str) -> dict:
    """The share of lines whose group of equals is exactly the group of their template, and the share of templates found whole."""
    with zipfile.ZipFile(RAW / f"loghub2/{name}.zip") as z:
        part = next(n for n in z.namelist() if n.endswith("log_structured.csv"))
        rows = [(r["EventId"], shape(r["Content"])) for r in csv.DictReader(io.TextIOWrapper(z.open(part), "utf-8", errors="replace", newline=""))]
    size, both, seen = Counter(e for e, _ in rows), Counter(rows), Counter(s for _, s in rows)
    whole = [e for (e, s), n in both.items() if n == size[e] == seen[s]]
    split = sorted(((sum(1 for (a, _) in both if a == e), size[e], e) for e in size if e not in set(whole)), key=lambda x: -x[1])[:8]
    return dict(lines=len(rows), templates=len(size), kinds_seen=len(seen), lines_grouped_right=round(sum(size[e] for e in whole) / len(rows), 4), templates_right=len(whole), largest_missed=[(e, n, pieces, next(s for a, s in both if a == e)[:140]) for pieces, n, e in split])


def trouble(half: str) -> dict:
    count, missed = Counter(), defaultdict(int)
    with zipfile.ZipFile(RAW / "loghub/BGL.zip") as z, z.open("BGL.log") as f:
        for i, line in enumerate(f):
            if i % EVERY or (i < HALF) != (half == "learn"):
                continue
            text = line.decode("utf-8", errors="replace").split(" ", 9)
            alert, said = text[0] != "-", reports_trouble(text[8] if len(text) > 8 else "", text[9] if len(text) > 9 else "")
            count[alert, said] += 1
            if alert != said:
                missed[alert, text[8] if len(text) > 8 else "", shape(text[9] if len(text) > 9 else "")[:90]] += 1
    alerts, told = count[True, True] + count[True, False], count[True, True] + count[False, True]
    return dict(lines=sum(count.values()), alerts=alerts, alerts_seen_as_trouble=round(count[True, True] / alerts, 4) if alerts else None, trouble_that_is_an_alert=round(count[True, True] / told, 4) if told else None,
                largest_missed=[(*k, n) for k, n in sorted(missed.items(), key=lambda p: -p[1])[:12]])


if __name__ == "__main__":
    which = sys.argv[1]
    with ProcessPoolExecutor(3) as pool:
        jobs = {name: pool.submit(kinds, name) for name in PARTS[which]} | {"BGL": pool.submit(trouble, which)}
        found = {name: job.result() for name, job in jobs.items()}
    for name, result in found.items():
        print(name, {k: v for k, v in result.items() if k != "largest_missed"}, *result["largest_missed"], sep="\n   ")
    if which == "test":
        (ROOT / "reports/log_reading.json").write_text(json.dumps(found, indent=1), encoding="utf-8", newline="\n")
