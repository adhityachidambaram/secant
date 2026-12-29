"""Turns PetShop (Amazon, CC BY 4.0) and AnoMod's Social Network part (Zenodo 18342898, CC BY 4.0) into the recording form the kit uses.
Written after both were unpacked and before any answer of Secant on them was seen. python real2.py <petshop dataset> <SN_data> <out>

PetShop: one reading every five minutes. An outage is 40 normal readings from the authors' own quiet file, the outage file's readings before the alarm, and its three after it. Quiet
cases are 43 readings in a row of the quiet file. Errors are requests times the share that was not answered. A service shows up as several nodes there (container, client, function);
naming any node of the authors' service counts as right, and the exact node is counted apart.
Social Network: every run is a recording of its own, so a faulty run follows the normal run on one clock, each from its first request on. Left out: three runs whose fault hits the whole
machine, since their authors name no service for them. Nothing that names a fault is handed over: run names and summary files stay behind."""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data  # noqa: F401  sets the path to the repository
from secant_court.said import shape

FRONT = "PetSite"


def write(out: Path, name: str, head: list[str], table: list[list], spans: list[dict], lines: list[dict], truth: dict) -> None:
    folder = out / name
    folder.mkdir(parents=True, exist_ok=True)
    keep = [i for i in range(len(head)) if i == 0 or any(r[i] not in ("", None) for r in table)]
    with (folder / "telemetry.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([head[i] for i in keep])
        w.writerows([r[i] for i in keep] for r in table)
    (folder / "traces.jsonl").write_text("".join(json.dumps(s) + "\n" for s in spans), encoding="utf-8")
    (folder / "logs.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
    (folder / "truth.json").write_text(json.dumps(dict(run=name, seed=0, also=[], **truth), indent=1), encoding="utf-8")


def part_of(node: str) -> str:
    """payforadoption_AWS::ECS::Container and payforadoption_client are one service."""
    return re.sub(r"(_AWS::.*|_client|_remote|_Database::.*)$", "", node)


def shop_rows(file: Path) -> list[tuple[float, dict]]:
    rows = list(csv.reader(file.open(encoding="utf-8")))
    names, metrics, stats, found = rows[0], rows[1], rows[2], []
    for r in rows[4:]:
        got = defaultdict(dict)
        for n, m, s, v in list(zip(names, metrics, stats, r))[1:]:
            if v != "":
                got[n][m, s] = float(v)
        cells = {}
        for n, g in got.items():
            for key, ours in ((("latency", "p50"), "latency-50"), (("latency", "p90"), "latency-90"), (("latency", "p95"), "latency-95"), (("latency", "p99"), "latency-99"), (("latency", "Average"), "latency-avg"), (("requests", "Sum"), "workload")):
                if key in g:
                    cells[f"{n}_{ours}"] = g[key]
            if ("availability", "Average") in g and ("requests", "Sum") in g:
                cells[f"{n}_error"] = round(g["requests", "Sum"] * (1 - g["availability", "Average"] / 100), 4)
        found.append((float(r[0]) + 150, cells))  # the middle of its five minutes
    return found


def petshop(root: Path, out: Path) -> None:
    for traffic in sorted(p for p in root.iterdir() if p.is_dir()):
        calm = shop_rows(traffic / "noissue/metrics.csv")

        def table(rows: list[tuple[float, dict]]) -> tuple[list[str], list[list]]:
            head = sorted({c for _, cells in rows for c in cells})
            return ["time", *head], [[t, *(cells.get(c, "") for c in head)] for t, cells in rows]
        for f in sorted(traffic.glob("t*/issue_*/target.json")):
            t = json.loads(f.read_text())
            rows, on, node = shop_rows(f.parent / "metrics.csv"), t["target"]["timestamp"], t["root_cause"]["node"]
            first = rows[0][0]
            joined = [(first - 300 * (40 - i), cells) for i, (_, cells) in enumerate(calm[-40:])] + rows
            head, cells = table(joined)
            names = sorted({c.rpartition("_")[0] for c in head[1:]} - {FRONT})
            write(out, f"petshop_{traffic.name.replace('_', '')}_{f.parent.parent.name}{f.parent.name.removeprefix('issue_')}", head, cells, [], [],
                  dict(kind=t["target"]["metric"], node=node, exact=node, fault_on=on, fault_off=rows[-1][0] + 1, system=dict(names=[FRONT, *names]), expect=dict(services=sorted({node} | {n for n in names if part_of(n) == part_of(node)}))))
        for i in range(13):
            a = i * (len(calm) // 13)
            part = calm[a:a + 43]
            head, cells = table(part)
            names = sorted({c.rpartition("_")[0] for c in head[1:]} - {FRONT})
            write(out, f"petshop_{traffic.name.replace('_', '')}_quiet{i}", head, cells, [], [], dict(kind="nothing", node=None, fault_on=part[39][0] + 150, fault_off=part[-1][0] + 1, system=dict(names=[FRONT, *names])))


def clock(text: str) -> float:
    return datetime.fromisoformat(text.strip()).replace(tzinfo=timezone.utc).timestamp()


TELLS = {"socialnet_container_cpu": "cpu", "socialnet_container_memory": "mem", "socialnet_container_network_receive": "net-in", "socialnet_container_network_transmit": "net-out"}
ASIDE = {"cadvisor", "node-exporter", "prometheus", "jaeger-agent"}


def kebab(name: str) -> str:
    return "nginx-thrift" if name.startswith("Nginx") else re.sub(r"(?<!^)(?=[A-Z])", "-", name).lower()


def run_of(root: Path, name: str) -> dict:
    """One run from its first request to its last: readings, the entry of every service into a request, and log lines counted by shape every five seconds."""
    rows = list(csv.DictReader(next((root / "trace_data").glob(f"{name}*/all_traces.csv")).open(encoding="utf-8")))
    by = {r["span_id"]: r for r in rows}
    alias = lambda s: "nginx-thrift" if s == "nginx-web-server" else s
    spans = []
    for r in rows:
        up = by.get(r["parent_span_id"])
        if up is not None and up["service"] == r["service"]:
            continue
        code = r["http_status_code"]
        inner = json.loads(r["tags"] or "{}")
        failed = str(inner.get("error", "")).lower() == "true"
        spans.append(dict(trace=r["trace_id"], service=alias(r["service"]), start=clock(r["start_time"]), seconds=float(r["duration_us"]) / 1e6, status=int(code) if code else 500 if failed else 200))
    a, b = min(s["start"] for s in spans), max(s["start"] + s["seconds"] for s in spans)
    cells = defaultdict(dict)
    for file, ours in TELLS.items():
        for f in (root / "metric_data").glob(f"{name}*/{file}.csv"):
            for r in csv.DictReader(f.open(encoding="utf-8")):
                n, t = r["container_label_com_docker_compose_service"], clock(r["timestamp"])
                if n not in ASIDE and a - 15 <= t <= b:
                    cells[round((t - a) // 15)][f"{n}_{ours}"] = float(r["value"])
    lines: dict[tuple, list] = {}
    for f in next((root / "log_data").glob(f"{name}*")).glob("*_.log"):
        node = kebab(f.stem.rstrip("_"))
        for text in f.open(encoding="utf-8", errors="replace"):
            m = re.match(r"\[(\d{4})-(\w{3})-(\d{2}) ([\d:.]+)\] <(\w+)>: (?:\([^)]*\) )?(.*)", text)
            if not m:
                continue
            t = datetime.strptime(f"{m[1]} {m[2]} {m[3]} {m[4] if '.' in m[4] else m[4] + '.0'}", "%Y %b %d %H:%M:%S.%f").replace(tzinfo=timezone.utc).timestamp()
            if a <= t <= b:
                got = lines.setdefault((round((t - a) // 5), node, m[5].upper(), shape(m[6])), [t, m[6][:400], 0])
                got[2] += 1
    return dict(start=a, end=b, spans=spans, cells=cells, lines=lines)


def joined(before: dict, after: dict) -> tuple[list[str], list[list], list[dict], list[dict], float, float]:
    shift, spans, lines, rows = after["start"] - before["end"] - 1, [], [], {}
    for run, move in ((before, shift), (after, 0.0)):
        spans += [dict(s, start=round(s["start"] + move, 6)) for s in run["spans"]]
        lines += [dict(time=round(t + move, 3), service=node, level=level, message=text, count=n) for (_, node, level, _), (t, text, n) in run["lines"].items()]
        rows |= {round(run["start"] + move + k * 15 + 7, 3): c for k, c in run["cells"].items()}
    head = sorted({c for r in rows.values() for c in r})
    return ["time", *head], [[t, *(rows[t].get(c, "") for c in head)] for t in sorted(rows)], spans, sorted(lines, key=lambda x: x["time"]), after["start"] - 0.5, after["end"] + 1


def cut(run: dict, a: float, b: float) -> dict:
    s = run["start"]
    opened = {}
    for x in run["spans"]:
        opened[x["trace"]] = min(opened.get(x["trace"], 1e18), x["start"])
    return dict(start=a, end=b, spans=[x for x in run["spans"] if a <= opened[x["trace"]] < b], cells={k - round((a - s) // 15): c for k, c in run["cells"].items() if a <= s + k * 15 < b}, lines={k: v for k, v in run["lines"].items() if a <= v[0] < b})


def social(root: Path, out: Path) -> None:
    runs = sorted(p.name.split("_traces")[0] for p in (root / "trace_data").iterdir() if p.is_dir())
    normal = run_of(root, next(r for r in runs if r.startswith("Normal")))
    names = lambda head: ["nginx-thrift", *sorted({c.rpartition("_")[0] for c in head[1:]} - {"nginx-thrift"})]
    middle = (normal["start"] + normal["end"]) / 2
    head, table, spans, lines, on, off = joined(cut(normal, normal["start"], middle), cut(normal, middle, normal["end"]))
    write(out, "social_quiet", head, table, spans, lines, dict(kind="nothing", node=None, fault_on=on, fault_off=off, system=dict(names=names(head))))
    for r in runs:
        m = re.match(r"(Svc_Kill|Code_Stop|DB_Redis_CacheLimit)_([A-Za-z]+)_", r)
        if not m:
            continue
        name = kebab(m[2].removesuffix("Service"))
        head, table, spans, lines, on, off = joined(normal, run_of(root, r))
        right = [f"{name}-service"] + ([f"{name}-redis"] if m[1].startswith("DB") else [])
        write(out, f"social_{r.rpartition('_2025')[0]}", head, table, spans, lines, dict(kind=m[1], node=right[-1], fault_on=on, fault_off=off, system=dict(names=names(head)), expect=dict(services=right)))


if __name__ == "__main__":
    out = Path(sys.argv[3])
    petshop(Path(sys.argv[1]), out)
    social(Path(sys.argv[2]), out)
    print(len(list(out.iterdir())), "written")
