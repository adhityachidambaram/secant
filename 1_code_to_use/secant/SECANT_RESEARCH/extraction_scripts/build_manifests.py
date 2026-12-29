"""Lists every reconstructed and every synthetic scenario with what is needed to make it again, and puts each one in a part.

python SECANT_RESEARCH/extraction_scripts/build_manifests.py --data-path <folder made by bench.suite build>"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT.parent), str(ROOT / "extraction_scripts")]

from build_incidents import CLASSES, notes, number  # noqa: E402

from bench.scenarios import forge, outages  # noqa: E402

PARTS = dict(train=("cpu_burn", "dependency_slow", "rate_limit", "lock_wait", "cache_miss_storm", "schema_dropped_column", "traffic_surge"), validation=("memory_leak", "permission_revoked", "pool_exhaustion", "busy_day"),
             test=("network_delay", "node_loss", "queue_poison", "int_overflow", "credential_expiry", "retry_storm", "two_faults", "nothing_wrong"))
PART = {kind: part for part, kinds in PARTS.items() for kind in kinds}
LIKENESS = {"dependency_slow": "similar: the original service was down, here it is slow", "network_delay": "similar: the original was congestion between data centres, here answers are late or lost", "node_loss": "same mechanism on a small scale: one process instead of many servers"}
RETOLD = ("outages", "outage_shapes")


def digest(folder: Path) -> str:
    h = hashlib.sha256()
    for f in sorted(folder.iterdir()):
        if f.is_file():
            h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()


def original(page: str | None, urls: dict[str, str]) -> dict | None:
    if not page:
        return None
    r = next(r for r in notes("incident_readings.psv") if r["page"] == page)
    url, section = urls[page], page.partition("@")[2]
    return dict(incident_id=number(url, section), organisation=r["organisation"], date=r["date"] or None, url=url, cause=r["root_cause"])


def main() -> None:
    ask = argparse.ArgumentParser()
    ask.add_argument("--data-path", type=Path, required=True)
    where = ask.parse_args().data_path
    pages = json.loads((ROOT / "metadata/pages_read.json").read_text(encoding="utf-8"))
    urls = {r["page"]: pages[int(r["page"].partition("@")[0])]["url"] for r in notes("incident_readings.psv")}
    rebuilt, made = [], []
    for folder in sorted((ROOT / "reconstructed_incidents/runs").iterdir()):
        x = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
        rebuilt.append(dict(scenario_id=x["run"], evidence_level=5, part=PART[x["kind"]], original_incident=original(x["origin"], urls), likeness=LIKENESS.get(x["kind"], "same mechanism on a small scale") if x["origin"] else None, mechanism=x["kind"], failure_class=CLASSES[x["failure_class"]][0] if x["failure_class"] is not None else None,
                            environment="eleven Python services as separate processes on one machine, SQLite, HTTP on localhost", topology="gateway > auth, catalog, orders; catalog > cache > db; orders > stock, payments, db, broker; payments > bank; worker > broker, db",
                            fault_configuration=dict(node=x["node"], also=x["also"], setting=x["fault"], second=x["second"], surge=x["surge"], seed=x["seed"], requests_per_second=x["requests_per_second"]), baseline_seconds=round(x["fault_on"] - x["first_sample"], 1), fault_seconds=round(x["fault_off"] - x["fault_on"], 1), recovery_seconds=round(x["last_sample"] - x["fault_off"], 1),
                            labels=dict(faulty_node=x["node"], shows_in=x["shows_in"], fault_on=x["fault_on"], fault_off=x["fault_off"]), causal_chain=x["causal_chain"], affected_components=[n for n in [x["node"], *x["also"]] if n], recovery="fault switched off, or process started again by the supervisor", telemetry=f"reconstructed_incidents/runs/{x['run']}",
                            telemetry_provenance=x["telemetry_provenance"], reproduce=f"python SECANT_RESEARCH/reconstructed_incidents/testbed/run.py --only {x['kind']} --seeds {x['seed']}", sha256=digest(folder)))
    for folder in sorted((ROOT / "synthetic_scenarios/cases").iterdir()):
        x = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
        parents = x["setting"].get("together", [x["parent"]])
        parts = {PART[p.rsplit("_", 1)[0]] for p in parents}
        made.append(dict(scenario_id=x["run"], evidence_level=6, part=parts.pop() if len(parts) == 1 else "set aside: its parents are in different parts", parents=parents, change=x["change"], setting=x["setting"], seed=x["change_seed"], mechanism=x["kind"], failure_class=CLASSES[x["failure_class"]][0] if x["failure_class"] is not None else None,
                         labels=dict(faulty_node=x["node"], also=x["also"], answerable=x["answerable"]), telemetry=f"synthetic_scenarios/cases/{x['run']}", telemetry_provenance=x["telemetry_provenance"], reproduce="python SECANT_RESEARCH/synthetic_scenarios/vary.py", sha256=digest(folder)))
    index = json.loads((where / "index.json").read_text(encoding="utf-8"))
    for c in index["incidents"]:
        told = outages.SOURCES.get(c["case"]) or forge.REAL_SOURCES.get(c["case"])
        entry = dict(scenario_id=f"data-{index['seed']}-{c['id']}", part="test", mechanism=c["case"], environment="DuckDB copy of a small data platform, SQL really run", labels=dict(cause=c["key"].get("cause"), also=c["key"].get("also"), false_alarm=bool(c["key"].get("false_alarm") or c["key"].get("type") == "false_alarm"), answerable=not c["key"].get("weak")),
                     seed=c["seed"], options=c["options"], telemetry_provenance="made by the project's own scenario writer", reproduce=f"python -m bench.suite build --out <folder> --seed {index['seed']} --n {index['n']}", sha256=digest(where / c["id"]))
        (rebuilt if c["group"] in RETOLD else made).append(entry | (dict(evidence_level=5, original_incident=dict(description=told if isinstance(told, str) else json.loads(json.dumps(told, default=str)))) if c["group"] in RETOLD else dict(evidence_level=6, change=c["group"])))
    for name, rows in (("reconstruction_manifest.jsonl", rebuilt), ("synthetic_scenario_manifest.jsonl", made)):
        (ROOT / name).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
        print(name, len(rows), dict(Counter(r["part"] for r in rows)))


if __name__ == "__main__":
    main()
