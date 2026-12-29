"""Turns the TeaStore runs (Zenodo 23787391, CC BY 4.0) into the recording form the kit uses. Written before any answer of Secant on them was seen.

For each scenario two cases: 10 minutes before the fault to 5 minutes after it, and 15 quiet minutes that end at least a minute before the fault.
Left out because they give the answer away or are the authors' own judgement: the version and fault fields, the verification files, Kubernetes' normal events (they show the
roll-out that put the fault in), and every diagnosis. python teastore.py <folder of archives> <out>"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
import tarfile
from collections import defaultdict
from datetime import datetime, timezone
from multiprocessing import Pool
from pathlib import Path

NAMES = ["teastore-webui", "teastore-auth", "teastore-image", "teastore-persistence", "teastore-recommender", "teastore-registry", "teastore-db"]
FULL = {"20261016T002739Z", "20261016T151716Z", "20261016T223053Z", "20261017T050131Z"}
STEP, KEPT = 5, 2000


def at(text: str) -> float:
    return datetime.fromisoformat(re.sub(r"Z$", "", text)[:26]).replace(tzinfo=timezone.utc).timestamp()


def whole(raw: bytes) -> dict:
    """A few files of the archive are empty."""
    try:
        return json.loads(raw)
    except ValueError:
        return {}


def service(pod: str) -> str:
    return next((n for n in NAMES if pod.startswith(n)), "")


def requests(raw: bytes) -> list[list[dict]]:
    """The server's side of every call, trace by trace."""
    text, read, out = raw.decode(), json.JSONDecoder(strict=False), []
    i = text.index("{", text.index('"traces"')) + 1
    while True:
        while text[i] in " ,\n\r\t":
            i += 1
        if text[i] == "}":
            return out
        _, i = read.raw_decode(text, i)
        x, i = read.raw_decode(text, text.index("{", i))
        spans = []
        for s in x["spans"]:
            tags = {t["key"]: t["value"] for t in s["tags"]}
            if tags.get("span.kind") != "server":
                continue
            status = tags.get("http.response.status_code") or tags.get("http.status_code")
            spans.append(dict(trace=x["traceID"][:16], service=x["processes"][s["processID"]]["serviceName"], start=s["startTime"] / 1e6, seconds=s["duration"] / 1e6, status=int(status) if status else 500 if tags.get("error") else 200))
        if spans:
            out.append(spans)


def write(folder: Path, traces: list, packs: list, events: list, begin: float, end: float, truth: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    held = [t for t in traces if begin <= min(s["start"] for s in t) < end]
    rows = int((end - begin) // STEP)
    cells = [defaultdict(list) for _ in range(rows)]
    for t in held:
        for s in t:
            b = int((s["start"] + s["seconds"] - begin) // STEP)
            if 0 <= b < rows:
                cells[b][s["service"], "s"].append(s)
    for when, pods in packs:
        b = int((when - begin) // STEP)
        if 0 <= b < rows:
            now = defaultdict(float)
            for pod, m in pods.items():
                for theirs, ours, scale in (("cpu_usage", "cpu", 1), ("memoria_usage_mb", "mem", 2 ** 20), ("fs_writes_bytes", "diskio", 1), ("cpu_throttled", "throttled", 1), ("restart_count", "restarts", 1)):
                    if m.get(theirs) is not None:
                        now[service(pod), ours] += m[theirs] * scale
            for k, v in now.items():
                cells[b][k].append(v)
    measures = ("cpu", "diskio", "error", "latency-50", "latency-90", "mem", "restarts", "throttled", "workload")
    spoke = {s["service"] for t in held for s in t}
    table = []
    for b, c in enumerate(cells):
        row: list = [round(begin + (b + 1) * STEP, 3)]
        for n in NAMES:
            got = c.get((n, "s"), [])
            took = sorted(s["seconds"] for s in got)
            own = {"error": sum(s["status"] >= 500 for s in got), "workload": len(got), "latency-50": took[len(took) // 2] if took else "", "latency-90": took[min(len(took) - 1, int(0.9 * len(took)))] if took else ""} if n in spoke else {}
            for m in measures:
                v = own.get(m, "") if m in ("error", "workload", "latency-50", "latency-90") else (sum(c[n, m]) / len(c[n, m]) if (n, m) in c else "")
                row.append(round(v, 6) if isinstance(v, float) else v)
        table.append(row)
    head = ["time"] + [f"{n}_{m}" for n in NAMES for m in measures]
    keep = [i for i in range(len(head)) if i == 0 or any(r[i] != "" for r in table)]
    with (folder / "telemetry.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([head[i] for i in keep])
        w.writerows([r[i] for i in keep] for r in table)
    every = max(1, -(-len(held) // KEPT))
    (folder / "traces.jsonl").write_text("".join(json.dumps(s) + "\n" for t in held[::every] for s in sorted(t, key=lambda s: s["start"])), encoding="utf-8")
    lines = []
    for e in events:
        if e.get("type") != "Warning" or not (who := service(e["involvedObject"]["name"])):
            continue
        times = sorted({e[k] for k in ("firstTimestamp", "lastTimestamp") if e.get(k)} or {e["metadata"]["creationTimestamp"]})
        lines += [dict(time=when, service=who, level="WARN", message=f"{e['reason']}: {e['message']}", count=1) for x in times if begin <= (when := at(x)) < end]
    (folder / "logs.jsonl").write_text("".join(json.dumps(x) + "\n" for x in sorted(lines, key=lambda x: x["time"])), encoding="utf-8")
    (folder / "truth.json").write_text(json.dumps(dict(truth, seed=0, also=[], system=dict(names=NAMES)), indent=1), encoding="utf-8")


def archive(job: tuple) -> list:
    path, out, notes = Path(job[0]), Path(job[1]), []

    def finish(name: str, got: dict) -> None:
        run, what = name.split("/")
        if not {"traces", "warm", "events", "packs"} <= set(got) or not got["traces"]:
            notes.append((name, "left out, lacks " + ", ".join(sorted({"traces", "warm", "events", "packs"} - set(got)))))
            return
        on = at(got["warm"]["fim"]) - got["warm"]["segundos"]
        packs = sorted(got["packs"], key=lambda p: p[0])
        first = min(min(s["start"] for s in t) for t in got["traces"])
        label, node = ("" if run in FULL else "early_") + f"{run}_{what}", "teastore-" + what.split("-")[1]
        if got.get("answer", {}).get("expected_service", node) != node:
            raise SystemExit(f"{name}: the folder says {node}, the authors' answer {got['answer']}")
        write(out / label, got["traces"], packs, got["events"], on - 600, on + 300, dict(run=label, kind=what.split("-", 2)[2], node=node, fault_on=on, fault_off=on + 300))
        until = min(first + 900, on - 60)
        if until - first >= 600:
            write(out / f"{label}_quiet", got["traces"], packs, got["events"], first, until, dict(run=label + "_quiet", kind="nothing", node=None, fault_on=first + (until - first) * 2 / 3, fault_off=until))
        notes.append((name, f"{node}, fault {on:.0f}, traces {len(got['traces'])}, readings {len(packs)}, quiet {until - first:.0f}s"))

    now, got = None, {}
    with tarfile.open(path, "r|gz") as tar:
        for m in tar:
            parts = [p for p in m.name.split("/") if p not in (".", "")]
            if len(parts) < 3 or not m.isfile():
                continue
            name = "/".join(parts[:2])
            if name != now:
                if now and got:
                    finish(now, got)
                now, got = name, {}
            f = parts[-1]
            if parts[2] == "evidence_packages_continuos":
                if d := whole(tar.extractfile(m).read()):
                    got.setdefault("packs", []).append((at(d["window_end"]), d["metrics_by_entity"]))
            elif len(parts) == 3 and f == "traces_full_scenario.json":
                got["traces"] = requests(tar.extractfile(m).read())
            elif len(parts) == 3 and f in ("warmup_pos_falha.json", "k8s_events_cluster.json", "avaliacao.json"):
                d = whole(tar.extractfile(m).read())
                if d:
                    got[{"w": "warm", "k": "events", "a": "answer"}[f[0]]] = d["items"] if f[0] == "k" else d
    if now and got:
        finish(now, got)
    return notes


if __name__ == "__main__":
    with Pool(4) as p:
        for notes in p.imap_unordered(archive, [(str(f), sys.argv[2]) for f in sorted(Path(sys.argv[1]).glob("teastore-2*.tar.gz"))]):
            for n in notes:
                print(*n, flush=True)
