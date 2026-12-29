"""Runs whole incident bundles through the whole of Secant: read_any, then investigate. The answers are marked against truth.json, which Secant never sees.

python product.py --recordings <folder> --code <repo> --places network|signs --keep 1.0 --out <file> [--only <text>]
--keep takes log lines, readings and requests out at random, as the examiner's thinning does; the alert stays."""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent


def thinned(folder: Path, out: Path, keep: float) -> Path:
    """The same draw for every version that is compared."""
    if keep >= 1:
        return folder
    r, out = random.Random(f"{folder.name} {keep}"), out / folder.name
    out.mkdir(parents=True)
    rows = list(csv.reader((folder / "telemetry.csv").open(encoding="utf-8")))
    with (out / "telemetry.csv").open("w", newline="", encoding="utf-8") as f:
        table = csv.writer(f)
        table.writerow(rows[0])
        table.writerows([[x[0], *(v if r.random() < keep else "" for v in x[1:])] for x in rows[1:]])
    lines = []
    for x in (folder / "logs.jsonl").read_text(encoding="utf-8").splitlines():
        e = json.loads(x)
        if n := sum(r.random() < keep for _ in range(e["count"])):
            lines.append(json.dumps(e | dict(count=n)))
    (out / "logs.jsonl").write_text("".join(x + "\n" for x in lines), encoding="utf-8")
    spans = [json.loads(x) for x in (folder / "traces.jsonl").read_text(encoding="utf-8").splitlines()]
    held = {t for t in sorted({s["trace"] for s in spans}) if r.random() < keep}
    (out / "traces.jsonl").write_text("".join(json.dumps(s) + "\n" for s in spans if s["trace"] in held), encoding="utf-8")
    (out / "truth.json").write_text((folder / "truth.json").read_text(encoding="utf-8"), encoding="utf-8")
    return out


def one(job: tuple) -> dict:
    code, folder, places, keep = job
    os.environ["SECANT_PLACES"] = places
    sys.path[:0] = [code, str(Path(code) / "SECANT_RESEARCH/ingestion")]
    import formats
    from ingest.anything.assemble import NotAnIncident, read_any
    from secant_court import court
    if os.environ.get("POINTS_JSON"):  # the points learned without one system
        from secant_court import points
        found = json.loads(Path(os.environ["POINTS_JSON"]).read_text())
        points.BELIEF, points.POINTS = found["belief"], found["points"]; points.WORDS = found.get("belief with news in the lines", 0.0)
    truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
    if "expect" in truth:
        right, fine = truth["expect"].get("services") or [], truth["expect"].get("also_ok_services") or []
    else:
        right, fine = [n for n in (truth["node"], *truth["also"]) if n], []
    with tempfile.TemporaryDirectory() as tmp:
        source = thinned(folder, Path(tmp) / "thin", keep)
        made = formats.write_all(source, Path(tmp) / "made")["otlp"]
        try:
            a = court.investigate(read_any(made, Path(tmp) / "evidence"))
        except NotAnIncident:
            a = dict(verdict="NOT_AN_INCIDENT")
        except Exception as why:  # an empty file or the like: counts as no answer, and is shown
            a = dict(verdict="CRASH", error=f"{type(why).__name__}: {why}"[:200])
    root = (a.get("root") or "").partition(":")[2]  # "service:" goes; names may hold colons themselves
    named = a.get("verdict") == "LIKELY_CAUSE" and bool(root)
    others = [k.partition(":")[2] for k, s in (a.get("suspects") or {}).items() if s.get("verdict") == "PLAUSIBLE"]
    return dict(case=folder.name, kind=truth.get("scenario") or truth["kind"], healthy=not right, right=(not named or root in fine) if not right else named and root in right, named=named, root=root, verdict=a.get("verdict"), band=str(a.get("band") or ""),
                confidence=a.get("confidence"), sure_wrong=named and root not in [*right, *fine] and str(a.get("band") or "").upper() in ("MEDIUM", "HIGH"), sure=named and str(a.get("band") or "").upper() in ("MEDIUM", "HIGH"), both=len(right) > 1 and set(right) <= {root, *others}, error=a.get("error"))


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--recordings", type=Path, nargs="+", required=True)
    a.add_argument("--code", default=str(HERE.parent / "repo"))
    a.add_argument("--places", default="network")
    a.add_argument("--keep", type=float, default=1.0)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--only", default="")
    a.add_argument("--choosing", action="store_true", help="only the recordings of the choosing side")
    a.add_argument("--workers", type=int, default=3)
    x = a.parse_args()
    found = [f for r in x.recordings for f in sorted(r.iterdir()) if (f / "truth.json").exists() and x.only in f.name]
    if x.choosing:
        from split import side
        found = [f for f in found if side("drawn", (t := json.loads((f / "truth.json").read_text(encoding="utf-8")))["kind"], t["seed"]) == "choose"]
    with ProcessPoolExecutor(x.workers) as pool:
        got = list(pool.map(one, [(str(Path(x.code).resolve()), f, x.places, x.keep) for f in found], chunksize=2))
    by = defaultdict(lambda: defaultdict(int))
    for g in got:
        for k in ("healthy" if g["healthy"] else "outages", g["kind"]):
            for what in ("right", "named", "sure", "sure_wrong"):
                by[k][what] += bool(g[what])
            by[k]["cases"] += 1
            by[k]["crash"] += g["verdict"] == "CRASH"
    x.out.parent.mkdir(parents=True, exist_ok=True)
    x.out.write_text(json.dumps(dict(places=x.places, keep=x.keep, summary=by, cases=got), indent=1), encoding="utf-8")
    print(x.places, x.keep, {k: dict(by[k]) for k in ("outages", "healthy") if k in by})


if __name__ == "__main__":
    main()
