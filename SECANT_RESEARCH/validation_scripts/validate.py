"""Checks the whole research folder and writes validation_report.json. Ends with 1 when something that must hold does not.

python SECANT_RESEARCH/validation_scripts/validate.py"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from schemas.incident import Incident  # noqa: E402

REQUIRED = ("master_incident_catalog.csv", "github_repository_catalog.csv", "research_paper_catalog.csv", "dataset_inventory.csv", "incident_taxonomy.json", "normalised_incidents.jsonl", "reconstruction_manifest.jsonl", "synthetic_scenario_manifest.jsonl", "dataset_provenance.json",
            "source_references.json", "download_manifest.csv", "model_evaluation_plan.md", "architecture.md", "reproducibility.md", "README.md")
SECRETS = {"cloud key": r"\bAKIA[0-9A-Z]{16}\b", "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY", "token": r"\b(ghp_|github_pat_|xox[bp]-|sk-[A-Za-z0-9]{20})[A-Za-z0-9_-]{10,}", "e-mail address": r"\b[\w.+-]+@(?!users\.noreply)[\w-]+\.(com|org|net|edu|in)\b"}
OURS = ("*.py", "*.md", "*.json", "*.jsonl", "*.csv", "*.psv", "*.txt")
LOCAL_ONLY = ("raw_datasets", "sources")
MOVED = 1.2
ALLOWED_GAPS = 5


def rows(name: str) -> list[dict]:
    with (ROOT / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f)) if name.endswith(".csv") else [json.loads(x) for x in f if x.strip()]


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def incidents() -> dict:
    found, bad = rows("normalised_incidents.jsonl"), []
    known = {r["url"]: r for r in rows("download_manifest.csv")}
    feeds = {*json.loads((ROOT / "metadata/feed_digests.json").read_text()).values()} | {r["sha256"] for r in known.values() if r["path"].startswith("raw_datasets/incident_collections/") and r["status"] == "acquired"}
    for r in found:
        try:
            Incident.model_validate(r)
        except ValueError as why:
            bad.append(f"{r['incident_id']}: {why}"[:200])
        if r["incident_date"] and not "2010-01-01" <= r["incident_date"] <= date.today().isoformat():
            bad.append(f"{r['incident_id']}: date {r['incident_date']}")
        if r["incident_date"] and r["publication_date"] and r["publication_date"] < r["incident_date"]:
            bad.append(f"{r['incident_id']}: published before it happened")
        source = known.get(r["source_url"])
        if r["source_type"] == "official_status_feed":
            if r["source_sha256"] not in feeds:
                bad.append(f"{r['incident_id']}: feed not in the manifest")
        elif not source or source["status"] != "acquired" or source["sha256"] != r["source_sha256"]:
            bad.append(f"{r['incident_id']}: source not acquired or changed")
    ids = Counter(r["incident_id"] for r in found)
    near = defaultdict(list)
    for r in found:
        if r["incident_date"]:
            near[r["organisation"], r["incident_date"], r["failure_subtype"]].append(r["incident_id"])
    return dict(checked=len(found), problems=bad + [f"{i} twice" for i, n in ids.items() if n > 1] + [f"possible repeat {v}" for v in near.values() if len(v) > 1], with_date=sum(bool(r["incident_date"]) for r in found), levels=dict(Counter(r["evidence_level"] for r in found)))


def files() -> dict:
    listed = [r for r in rows("download_manifest.csv") if r["status"] == "acquired"]
    here = [r for r in listed if (ROOT / r["path"]).is_file()]
    with ThreadPoolExecutor(6) as pool:
        same = list(pool.map(lambda r: sha(ROOT / r["path"]) == r["sha256"], here))
    return dict(listed=len(listed), present=len(here), problems=[r["path"] for r, ok in zip(here, same) if not ok], published_checksum_matched=sum(r["checksum_ok"] == "yes" for r in listed))


def scenarios() -> dict:
    built, made, bad = rows("reconstruction_manifest.jsonl"), rows("synthetic_scenario_manifest.jsonl"), []
    part = {r["scenario_id"]: r["part"] for r in built}
    for r in built + made:
        if r["evidence_level"] not in (5, 6) or not r["sha256"] or "reproduce" not in r or "historical" in r["telemetry_provenance"]:
            bad.append(f"{r['scenario_id']}: label")
    for r in made:
        for p in r.get("parents", []):
            if p not in part:
                bad.append(f"{r['scenario_id']}: parent {p} missing")
            elif not r["part"].startswith("set aside") and part[p] != r["part"]:
                bad.append(f"{r['scenario_id']}: in {r['part']}, parent in {part[p]}")
    mixed = defaultdict(set)
    for r in built:
        if "topology" in r:
            mixed[r["mechanism"]].add(r["part"])
    bad += [f"{m} in {sorted(p)}" for m, p in mixed.items() if len(p) > 1]
    return dict(reconstructed=len(built), synthetic=len(made), problems=bad, parts=dict(Counter(r["part"] for r in built + made)))


def visible() -> dict:
    """Did the fault leave a mark in the measure it was meant to show in? If not, its label is not proven and the run is set aside."""
    seen, unproven, holes = 0, [], []
    for folder in sorted((ROOT / "reconstructed_incidents/runs").iterdir()):
        truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
        with (folder / "telemetry.csv").open(encoding="utf-8", newline="") as f:
            table = list(csv.DictReader(f))
        quiet = [c for c in table[0] if c.endswith("_mem") and sum(not r[c] for r in table) > ALLOWED_GAPS and c != f"{truth['node']}_mem"]
        holes += [f"{folder.name}: {c}" for c in quiet]
        if not truth["shows_in"]:
            continue
        during, before = [r for r in table if truth["fault_on"] + 2 <= float(r["time"]) < truth["fault_off"]], [r for r in table if float(r["time"]) < truth["fault_on"]]
        node = truth["seen_at"]
        measure = "latency-50" if truth["shows_in"] == "latency" else truth["shows_in"]
        mean = lambda part: sum(float(r[f"{node}_{measure}"] or 0) for r in part) / len(part)
        gone = measure == "missing" and sum(not r[f"{node}_mem"] for r in during) >= len(during) - 3
        if gone or (measure != "missing" and mean(during) > MOVED * mean(before) + 1e-9):
            seen += 1
        else:
            unproven.append(folder.name)
    return dict(visible=seen, unproven=unproven, problems=holes)


def secrets() -> dict:
    found, looked = [], 0
    for pattern in OURS:
        for f in ROOT.rglob(pattern):
            if f.relative_to(ROOT).parts[0] in LOCAL_ONLY or "__pycache__" in f.parts:
                continue
            looked += 1
            text = f.read_text(encoding="utf-8", errors="replace")
            found += [f"{f.relative_to(ROOT).as_posix()}: {name}" for name, p in SECRETS.items() if re.search(p, text) and f.name != "validate.py"]
    return dict(files=looked, problems=found)


def main() -> int:
    missing = [n for n in REQUIRED if not (ROOT / n).is_file()]
    parts = dict(required_files=dict(problems=missing), incidents=incidents(), files=files(), scenarios=scenarios(), faults_visible=visible(), secrets=secrets())
    catalogues = {n: len(rows(n)) for n in REQUIRED if n.endswith((".csv", ".jsonl"))}
    aside = json.loads((ROOT / "metadata/quarantine.json").read_text(encoding="utf-8"))
    problems = sum(len(p.get("problems", [])) for p in parts.values())
    report = dict(date=date.today().isoformat(), passed=problems == 0, problems=problems, checks=parts, rows=catalogues, set_aside=dict(total=len(aside), by_reason=dict(Counter(a["kind"] for a in aside)), list="metadata/quarantine.json"),
                  not_checked=["whether a second reader would name the same cause", "whether the abstracts of the papers agree with the full papers", "dates where the page prints no year, noted in metadata/date_notes.json"])
    (ROOT / "validation_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps({k: {a: (b if not isinstance(b, list) or len(b) < 12 else b[:12]) for a, b in v.items()} for k, v in parts.items()}, indent=1)[:5000]); print("passed" if report["passed"] else f"{problems} problems", catalogues)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
