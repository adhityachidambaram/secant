"""Phases 4 to 6 and 8: how good is the investigation around the answer? Measured through the whole product on recordings of drawn systems.

For each recording (raw bundle with its alert -> read_any -> investigate):
  hypotheses     how many services were weighed, and whether the faulty one was among them
  causal chain   of the links between two services in the chain, the share that is a real call in the system (either way)
  dependency map of the calls the system really makes, the share found in the requests (recall), and of those found, the share that is real (precision)
  cost           seconds and tool calls of the investigation

python SECANT_RESEARCH/benchmarking/investigation_quality.py --seeds 1-1999 --out SECANT_RESEARCH/reports/investigation_quality.json"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYSTEMS = ROOT / "reconstructed_incidents/systems"


def one(job: tuple) -> dict:
    code, folder = job
    sys.path[:0] = [code, str(Path(code) / "SECANT_RESEARCH/ingestion")]
    import formats
    from ingest.anything.assemble import read_any
    from secant_court import court
    truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
    calls = {(a, c[0]) for a, found in truth["system"]["calls"].items() for c in found}
    with tempfile.TemporaryDirectory() as tmp:
        began = time.perf_counter()
        answer = court.investigate(read_any(formats.write_all(folder, Path(tmp) / "made")["otlp"], Path(tmp) / "evidence"))
        took = time.perf_counter() - began
    names = [h.rpartition(":")[2] for h in (answer.get("hypotheses") or {})]
    chain = answer.get("causal_chain") or []
    links = list(zip(chain, chain[1:]))
    found = {(e["asker"], e["asked"]) for e in answer.get("dependency_graph") or []}
    right = {truth["node"], *truth["also"]} if truth["node"] else set()
    return dict(case=folder.name, kind=truth["kind"], healthy=not truth["node"], root_right=bool(right) and (answer.get("root") or "").rpartition(":")[2] in right,
                hypotheses=len(names), faulty_among_hypotheses=bool(right & set(names)), links=len(links), real_links=sum((a, b) in calls or (b, a) in calls for a, b in links),
                calls=len(calls), calls_found=len(calls & found), found=len(found), seconds=round(took, 3), tool_calls=(answer.get("usage") or {}).get("tool_calls"))


def main() -> None:
    ask = argparse.ArgumentParser()
    ask.add_argument("--seeds", required=True)
    ask.add_argument("--code", default=str(ROOT.parent))
    ask.add_argument("--out", type=Path, required=True)
    a = ask.parse_args()
    low, high = map(int, a.seeds.split("-"))
    folders = [f for f in sorted(SYSTEMS.iterdir()) if (f / "truth.json").exists() and low <= json.loads((f / "truth.json").read_text(encoding="utf-8"))["seed"] <= high]
    with ProcessPoolExecutor(3) as pool:
        rows = list(pool.map(one, [(str(Path(a.code).resolve()), f) for f in folders], chunksize=4))
    faults = [r for r in rows if not r["healthy"]]
    s = lambda k, rs=faults: sum(r[k] for r in rs)
    result = dict(seeds=a.seeds, systems=len(rows), faults=len(faults),
                  hypotheses=dict(mean_per_fault=round(s("hypotheses") / max(len(faults), 1), 2), faulty_among_them=s("faulty_among_hypotheses"), root_right=s("root_right")),
                  causal_chain=dict(links=s("links"), real_calls=s("real_links"), share=round(s("real_links") / max(s("links"), 1), 3)),
                  dependency_map=dict(calls_in_systems=s("calls", rows), found_and_real=s("calls_found", rows), found=s("found", rows),
                                      recall=round(s("calls_found", rows) / max(s("calls", rows), 1), 3), precision=round(s("calls_found", rows) / max(s("found", rows), 1), 3)),
                  cost=dict(median_seconds=sorted(r["seconds"] for r in rows)[len(rows) // 2], slowest_seconds=max(r["seconds"] for r in rows), median_tool_calls=sorted(r["tool_calls"] or 0 for r in rows)[len(rows) // 2]))
    kinds = defaultdict(Counter)
    for r in faults:
        kinds[r["kind"]].update(cases=1, root_right=r["root_right"], among=r["faulty_among_hypotheses"])
    result["by_kind"] = {k: dict(v) for k, v in sorted(kinds.items())}
    a.out.write_text(json.dumps(dict(result=result, rows=rows), indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "by_kind"}, indent=1))


if __name__ == "__main__":
    main()
