"""The other measurements in docs/results/, made ready for the page that compares them. Read as they are; nothing is computed that a file doesn't hold."""
from __future__ import annotations

import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parent.parent / "docs" / "results"
VERSIONS = {"now": ("This version", True), "now_without_ledger": ("This version, no ledger", False), "before": ("First version", True), "before_without_ledger": ("First version, no ledger", False)}
WAYS = {"court": "The engine alone", "links": "The engine, a model proposes links", "one_call": "One question to a model", "tool_agent": "A model with the same tools"}


def _read(name: str) -> dict:
    file = RESULTS / f"{name}.json"
    return json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}


def more() -> dict:
    """A result file that didn't come with this copy leaves its list empty."""
    detection, scale, models, live = (_read(n) for n in ("detection", "scale", "models", "signals"))
    return dict(versions=[_version(key, _read(key)) for key in VERSIONS if (RESULTS / f"{key}.json").is_file()], detection=[_detector(r) for r in detection.get("rows", [])],
                healthy_days=detection.get("healthy_days", 0), speed=scale.get("rows", []), methods=_methods(models),
                live=dict(live, healthy=[{k: v for k, v in h.items() if k != "by_measure"} for h in live["healthy"]]) if live else None)


def _version(key: str, found: dict) -> dict:
    keep = ("n", "right", "settled_right", "settled_wrong", "innocent_blamed", "median_seconds", "slowest_seconds")
    groups = [dict(name=name.replace("_", " "), **{k: s[k] for k in keep}) for name, s in found["summary"].items()]
    return dict(key=key, name=VERSIONS[key][0], ledger=VERSIONS[key][1], seed=found["seed"], engine=found["engine"]["code_config_sha256"], groups=groups)


def _detector(r: dict) -> dict:
    return dict(series=r["series"], fault=None if r["fault"] == "none" else r["fault"], detector=r["detector"], n=r["n"], false_alarms_per_100_days=r.get("false_alarms_per_100_days"),
                seen=r.get("seen"), median_day=r.get("median_day"))


def _methods(models: dict) -> list[dict]:
    out = []
    for key, m in models.items():
        if isinstance(m, dict) and "right" in m:
            model, _, way = key.rpartition(" ")
            out.append(dict(way=WAYS.get(way, way), model=model or None, n=models["incidents"], right=m["right"], confidently_wrong=m["confidently_wrong"], seconds=m["seconds"], tokens=m["tokens"]))
    return out
