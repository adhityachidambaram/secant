"""What the service investigation sees on each recording, through the whole product (raw bundle -> read_any -> investigate), kept for comparing
when a cause should be named at all. Seeds are chosen on the command line; the comparison reads only learning seeds.

python SECANT_RESEARCH/benchmarking/healthy_features.py --seeds 1-1999 --out rows/product_learn.json"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent), str(ROOT / "ingestion")]

import formats  # noqa: E402

SYSTEMS = ROOT / "reconstructed_incidents/systems"


def one(folder: Path) -> dict:
    from ingest.anything.assemble import read_any
    from secant_court import court, telemetry, where
    seen = {}
    rank = telemetry.rank

    def kept(*a, **k):
        out = rank(*a, **k)
        seen["ranked"] = [dict(node=r.node, out=list(r.out), rise=float(getattr(r, "rise", 0.0) or 0.0), own=bool(r.own), belief=r.belief, sure=bool(r.sure), since=r.since) for r in out[:5]]
        return out
    where.rank = kept
    truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        made = formats.write_all(folder, Path(tmp) / "made")["otlp"]
        out = read_any(made, Path(tmp) / "evidence")
        spans = [json.loads(x) for x in (out / "traces.jsonl").read_text(encoding="utf-8").splitlines()]
        answer = court.investigate(out)
    after = [s for s in spans if s["start"] >= truth["fault_on"]]
    before = [s for s in spans if s["start"] < truth["fault_on"]]
    share = lambda xs: sum(s["status"] >= 500 for s in xs) / max(len(xs), 1)
    return dict(case=folder.name, kind=truth["kind"], seed=truth["seed"], right=[n for n in (truth["node"], *truth["also"]) if n], root=(answer.get("root") or "").rpartition(":")[2],
                verdict=answer.get("verdict"), ranked=seen.get("ranked", []), failed_after=share(after), failed_before=share(before))


def main() -> None:
    ask = argparse.ArgumentParser()
    ask.add_argument("--seeds", required=True)
    ask.add_argument("--out", type=Path, required=True)
    a = ask.parse_args()
    low, high = map(int, a.seeds.split("-"))
    folders = [f for f in sorted(SYSTEMS.iterdir()) if low <= json.loads((f / "truth.json").read_text(encoding="utf-8"))["seed"] <= high]
    with ProcessPoolExecutor(3) as pool:
        rows = list(pool.map(one, folders, chunksize=4))
    a.out.write_text(json.dumps(rows), encoding="utf-8")


if __name__ == "__main__":
    main()
