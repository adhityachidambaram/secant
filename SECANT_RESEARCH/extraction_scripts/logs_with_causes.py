"""Cuts two public sources into one folder per failure, each with its log lines and the known cause, for train_ranker.py.

  OpenStack-RCA-Bench  64 injected failures, the journal of the machines. Lines that hold the injector's own commands are dropped: they name the answer
  MSDS                 31 restarts of containers during a load test, times taken from the reports of the experiment

The split into learning and test is fixed in benchmarking/model_evaluation_plan.md. Archives are read in place. Run with -I:
python -I SECANT_RESEARCH/extraction_scripts/logs_with_causes.py learn|test"""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW, OUT = ROOT / "raw_datasets", ROOT / "raw_datasets/logs_with_causes"
BENCH = "openstack-rca-bench-main/rca-framework/incidents/"
OURS = re.compile(r"COMMAND=|rca_fault|sudo|sshd|pam_unix|tripleo-admin", re.I)  # what the injector does on the machine, not what the failure does
PROXY = {"nova-api": "nova_osapi", "keystone": "keystone_public", "heat-api-cfn": "heat_cfn"}  # what HAProxy calls a service in a TripleO installation
BEFORE, AFTER, LEARNED = 600, 60, 15  # seconds around a restart, and how many of the restarts are for learning


def seconds(moment: str) -> float:
    at = datetime.fromisoformat(re.sub(r"(\.\d{6})\d+", r"\1", moment))
    return at.replace(tzinfo=at.tzinfo or timezone.utc).timestamp()


def write(source: str, case: str, part: str, truth: dict, lines: list[dict]) -> None:
    folder = OUT / part / source / case
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "truth.json").write_text(json.dumps(truth), encoding="utf-8", newline="\n")
    (folder / "logs.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8", newline="\n")


def bench(part: str) -> int:
    done = 0
    with zipfile.ZipFile(RAW / "benchmarks/openstack_rca_bench/openstack-rca-bench-main_v2.zip") as z:
        for case in sorted({m[0] for n in z.namelist() if (m := re.search(r"INC-\d{4}-\d+", n))}):
            if (int(hashlib.sha256(case.encode()).hexdigest(), 16) % 2 == 0) != (part == "learn"):
                continue
            what, back = (json.loads(z.read(f"{BENCH}{case}/metadata.json"))[k] for k in ("injection", "recovery"))
            found = json.loads(gzip.decompress(z.read(f"{BENCH}{case}/raw_logs.json.gz")))["logs"]
            lines = [dict(time=seconds(x["timestamp"]), service="", level="", message=x["line"], count=1) for x in found if not OURS.search(x["line"][:400])]
            also = [n for n in (what.get("actual_container"), PROXY.get(what["service"])) if n]
            write("openstack", case, part, dict(run=case, node=what["service"], also=also, kind=what["scenario"], fault_on=seconds(what["injection_time"]), fault_off=seconds(back["recovery_time"])), lines)
            done += 1
    return done


def msds(part: str) -> int:
    csv.field_size_limit(10 ** 9)
    with zipfile.ZipFile(RAW / "metrics/msds/concurrent data.zip") as z:
        hooks = []
        for name in ("boot", "image", "network"):
            for task in json.loads(z.read(f"concurrent data/reports/output_{name}.json"))["tasks"]:
                hooks += [(r["started_at"], re.search(r"restart_(\w+?)_container", h["config"]["action"]["sys_call"])[1]) for s in task["subtasks"] for w in s["workloads"] for h in w["hooks"] for r in h["results"]]
        hooks.sort()
        with z.open("concurrent data/logs/logs_aggregated_concurrent.csv") as f:
            rows = [(seconds(r["@timestamp"]), r["programname"], r["log_level"], r["Payload"] or r["message"] or "") for r in csv.DictReader(io.TextIOWrapper(f, "utf-8", errors="replace", newline="")) if r["@timestamp"]]
    rows.sort()
    programs, done = sorted({r[1] for r in rows if r[1]}), 0
    for i, (at, who) in enumerate(hooks):
        if (i < LEARNED) != (part == "learn"):
            continue
        end = min(at + AFTER, hooks[i + 1][0] if i + 1 < len(hooks) else at + AFTER)
        lines = [dict(time=t, service=p, level=v, message=text[:400], count=1) for t, p, v, text in rows if at - BEFORE <= t < end]
        write("msds", f"restart_{i:02}", part, dict(run=f"restart_{i:02}", node=who, also=[p for p in programs if p.split("-")[0] == who], kind="restarted", fault_on=at, fault_off=end), lines)
        done += 1
    return done


if __name__ == "__main__":
    print(dict(openstack=bench(sys.argv[1]), msds=msds(sys.argv[1])))
