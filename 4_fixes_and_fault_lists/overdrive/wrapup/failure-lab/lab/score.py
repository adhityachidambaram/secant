"""Runs a Secant checkout on the evidence of every case, away from the answers, and marks what it says."""
from __future__ import annotations

import json
import os
import resource
import shutil
import sys
import tempfile
import time
from pathlib import Path

SURE = ("MEDIUM", "HIGH")
bare = lambda x: str(x or "").split(":", 1)[-1] if ":" in str(x or "") else str(x or "")


def answer(job):
    """One case. Secant gets a copy in a folder with another name, and nothing else."""
    code, folder = job
    if code not in sys.path:
        sys.path.insert(0, code)
    out = dict(id=Path(folder).name)
    t = time.perf_counter()
    try:
        from ingest.anything.assemble import NotAnIncident, read_any
        from secant_court import court
        with tempfile.TemporaryDirectory(prefix="in_") as tmp:
            b = Path(tmp) / "incident"
            shutil.copytree(folder, b)
            known = all((b / x).exists() for x in ("alert.json", "jobs.json", "runs.json"))
            try:
                a = court.investigate(b if known else read_any(b, Path(tmp) / "read"))
            except NotAnIncident as e:
                a = dict(verdict="NOT_AN_INCIDENT", said=str(e)[:200])
        out.update(verdict=a.get("verdict"), root=a.get("root"), band=str(a.get("band") or ""), confidence=a.get("confidence"), causes=a.get("causes") or [], confirmed=a.get("others_confirmed") or [],
                   plausible=a.get("others_plausible") or [], summary=str(a.get("root_summary") or "")[:300], reasons=((a.get("closure") or {}).get("reasons") or [])[:4], flags=[str(f)[:120] for f in (a.get("injection_flags") or [])][:6])
    except Exception as e:  # a crash is a result
        out.update(verdict="CRASHED", error=f"{type(e).__name__}: {e}"[:300])
    out.update(seconds=round(time.perf_counter() - t, 2), peak_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024))
    return out


def mark(t: dict, a: dict) -> dict:
    """right, partly (several causes, not all named), held back, unsure and wrong, sure and wrong, crashed."""
    named = a.get("verdict") in ("LIKELY_CAUSE", "ROOT_CAUSE") and bool(a.get("root"))
    sure = named and a.get("band", "").upper() in SURE
    root = bare(a.get("root")) if named else None
    m = dict(id=t["id"], family=t["family"], kind=t["kind"], sure=sure, root=root)
    if a.get("verdict") == "CRASHED":
        return {**m, "result": "crashed", "note": a.get("error")}
    if t["healthy"]:
        ok = not named or (t.get("monitor_change") and root == t["monitor_change"])
        return {**m, "result": "right" if ok else "sure and wrong" if sure else "unsure and wrong", "note": None if ok else "blamed someone on a healthy day"}
    keys = [{*c["accept"], *([c["change"]] if c.get("change") else [])} for c in t["causes"]]
    said = {bare(x) for x in ([a.get("root")] if named else []) + (a.get("confirmed") or []) + (a.get("plausible") or []) + ((a.get("causes") or []) if named else [])}
    hit = [bool(k & said) for k in keys]
    m.update(found=sum(hit), of=len(keys), change_named=[c.get("change") in said for c in t["causes"] if c.get("change")])
    if not named:
        return {**m, "result": "said all is well" if a.get("verdict") == "FALSE_ALARM" else "held back", "note": None}
    if not any(root in k for k in keys):
        note = "named a sufferer" if root in t.get("affected", []) else "named a change that did nothing" if len(root) == 8 and all(x in "0123456789abcdef" for x in root) else "named a bystander"
        return {**m, "result": "sure and wrong" if sure else "unsure and wrong", "note": note}
    extra = sorted(x for x in said if not any(x in k for k in keys))
    return {**m, "result": "right" if all(hit) else "partly", "extra": extra, "note": None if all(hit) else f"{sum(hit)} of {len(keys)} causes named"}
