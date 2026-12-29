"""Rebuilds real failure mechanisms on the test system and records what is measured: before the fault, during it and after it is taken away.

The mechanism comes from a published incident; the numbers do not. Nothing recorded here may be called data of the original incident.

python SECANT_RESEARCH/reconstructed_incidents/testbed/run.py [--only name,...] [--seeds 1,2,3] [--together 3]"""
from __future__ import annotations

import argparse
import csv
import json
import queue
import random
import shutil
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection, HTTPException
from pathlib import Path

import psutil

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "runs"
sys.path.insert(0, str(HERE))

from service import NAMES, TOP  # noqa: E402

BEFORE, DURING, AFTER = 24, 20, 8

# node: where the fault is put. origin: page number or feed entry in metadata/*_readings.psv. fault(rng): what is switched on there.
FAULTS = {
    "cpu_burn": dict(node="auth", origin="181", klass=9, measure="cpu", chain=["rule with a bad pattern", "auth uses a whole core", "every request waits"], fault=lambda r: dict(pattern=r"(a+)+$", length=r.choice([18, 19]))),
    "memory_leak": dict(node="catalog", origin="177", klass=9, measure="mem", chain=["release that keeps every request", "memory of catalog grows"], fault=lambda r: dict(leak=r.choice([300, 500, 800]))),
    "lock_wait": dict(node="db", origin="63", klass=6, measure="latency", chain=["migration takes an exclusive lock", "queries wait", "callers wait"], fault=lambda r: dict(lock=r.uniform(0.3, 0.7))),
    "pool_exhaustion": dict(node="orders", origin="79", klass=9, measure="pool", chain=["transaction kept open too long", "no free connection", "orders fail"], fault=lambda r: dict(hold=r.uniform(0.9, 1.4))),
    "rate_limit": dict(node="bank", origin="127", klass=7, measure="error", chain=["bank refuses part of the calls", "payments tries again", "orders slower"], fault=lambda r: dict(refuse=r.uniform(0.5, 0.8))),
    "dependency_slow": dict(node="bank", origin="105", klass=7, measure="latency", chain=["outside service slow", "payments waits", "orders wait"], fault=lambda r: dict(slow=r.uniform(0.25, 0.6))),
    "cache_miss_storm": dict(node="cache", origin="76", klass=6, measure="latency", chain=["cache lifetime cut to nothing", "every read goes to the database"], fault=lambda r: dict(ttl=0), items=12),
    "permission_revoked": dict(node="stock", origin="10", klass=5, measure="error", chain=["stock gets a wrong key", "database refuses it", "orders fail"], fault=lambda r: dict(key="rotated")),
    "credential_expiry": dict(node="auth", origin="201@November 18 20:30", klass=5, measure="error", chain=["signing credential expires", "every check is refused", "all requests fail"], fault=lambda r: dict(expires_in=0)),
    "schema_dropped_column": dict(node="db", origin="193@August 5 15:42", klass=2, measure="error", chain=["migration renames a column", "stock query fails", "orders fail"], fault=lambda r: dict(run=["ALTER TABLE items RENAME COLUMN left_over TO remaining"]), undo=dict(run=["ALTER TABLE items RENAME COLUMN remaining TO left_over"])),
    "int_overflow": dict(node="db", origin="73@May 16 07:17", klass=9, measure="error", chain=["key reaches the largest 32-bit value", "inserts fail", "orders fail"], fault=lambda r: dict(run=[f"INSERT INTO orders (id, item) VALUES ({TOP}, 0)"]), undo=dict(run=[f"DELETE FROM orders WHERE id = {TOP}"])),
    "queue_poison": dict(node="worker", origin="139", klass=9, measure="queue", chain=["message that cannot be handled", "worker stops", "message comes back", "worker stops again"], put_on="broker", fault=lambda r: dict(put="bad"), undo=dict(drop="bad")),
    "network_delay": dict(node="stock", origin="191", klass=6, measure="latency", seen_at="orders", chain=["answers of stock are late or lost on the way", "orders wait"], fault=lambda r: dict(wire=r.uniform(0.15, 0.4), lost=r.uniform(0, 0.15))),
    "node_loss": dict(node="stock", origin="82", klass=6, measure="missing", chain=["process of stock is stopped", "calls are refused", "orders fail"], kill=True, fault=lambda r: {}),
    "retry_storm": dict(node="bank", also=["payments"], origin="88", klass=7, measure="workload", chain=["bank refuses calls", "payments tries many times without a pause", "bank gets far more calls"], fault=lambda r: dict(refuse=0.9), second=("payments", dict(tries=15, pause=0.0))),
    "two_faults": dict(node="bank", also=["catalog"], origin=None, klass=7, measure="latency", chain=["two unrelated faults at once"], fault=lambda r: dict(slow=0.4), second=("catalog", dict(leak=700))),
    "traffic_surge": dict(node=None, origin="215", klass=7, measure="workload", chain=["four times the requests"], surge=4, fault=lambda r: {}),
    "busy_day": dict(node=None, origin=None, klass=None, measure=None, chain=[], surge=1.25, fault=lambda r: {}),
    "nothing_wrong": dict(node=None, origin=None, klass=None, measure=None, chain=[], fault=lambda r: {}),
}


def ask(port: int, path: str, body: dict | None = None, wait: float = 1.0) -> dict | None:
    line = HTTPConnection("127.0.0.1", port, timeout=wait)
    try:
        line.request("POST" if body is not None else "GET", path, json.dumps(body) if body is not None else None)
        return json.loads(line.getresponse().read())
    except (OSError, HTTPException, ValueError):
        return None
    finally:
        line.close()


class Lab:
    def __init__(self, base: int, folder: Path, seed: int):
        self.base, self.folder, self.seed, self.alive = base, folder, seed, True
        self.stopped: set[str] = set()
        self.lines = {n: HTTPConnection("127.0.0.1", self.port(n), timeout=1.0) for n in NAMES}
        self.doors: queue.LifoQueue = queue.LifoQueue()
        con = sqlite3.connect(folder / "shop.db")
        con.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, price REAL, left_over INTEGER)")
        con.executemany("INSERT INTO items VALUES (?, ?, 1000)", [(i, i * 1.5) for i in range(200)])
        con.execute(f"CREATE TABLE orders (id INTEGER PRIMARY KEY CHECK (id <= {TOP}), item INTEGER, done INTEGER DEFAULT 0)")
        con.commit()
        con.close()
        self.jobs = {n: self.start(n) for n in NAMES}
        self.restarts = 0
        for n in NAMES:
            while ask(self.port(n), "/_stats") is None:
                time.sleep(0.1)
        threading.Thread(target=self.watch, daemon=True).start()

    def port(self, name: str) -> int:
        return self.base + NAMES.index(name)

    def start(self, name: str) -> psutil.Popen:
        return psutil.Popen([getattr(sys, "_base_executable", sys.executable), "-B", str(HERE / "service.py"), name, str(self.base), str(self.folder), str(self.seed)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def watch(self):
        """A supervisor, as most platforms have one: a process that ends is started again."""
        while self.alive:
            for n, job in list(self.jobs.items()):
                if self.alive and job.poll() is not None and n not in self.stopped:
                    self.restarts += 1
                    self.jobs[n] = self.start(n)
            time.sleep(0.3)

    def close(self):
        self.alive = False
        for job in self.jobs.values():
            try:
                job.kill()
            except psutil.Error:
                pass


def watch(line: HTTPConnection) -> dict | None:
    """Readings over a line that stays open: a new one each time would use up the ports of the machine."""
    try:
        line.request("GET", "/_stats")
        return json.loads(line.getresponse().read())
    except (OSError, HTTPException, ValueError):
        line.close()
        return None


def load(lab: Lab, rate: list[float], until: float, rng: random.Random, pool: ThreadPoolExecutor, items: int):
    count = 0
    while time.time() < until:
        count += 1
        path = f"/{'buy' if rng.random() < 0.5 else 'show'}/{rng.randrange(items)}"
        pool.submit(send, lab, path, f"t{count}")
        time.sleep(rng.expovariate(rate[0]))


def send(lab: Lab, path: str, trace: str):
    try:
        line = lab.doors.get_nowait()
    except queue.Empty:
        line = HTTPConnection("127.0.0.1", lab.port("gateway"), timeout=6)
    try:
        line.request("GET", path, headers={"X-Trace": trace})
        line.getresponse().read()
    except (OSError, HTTPException):
        line.close()
    lab.doors.put(line)


def sample(lab: Lab, name: str, seen: dict) -> tuple[dict, dict]:
    got = watch(lab.lines[name])
    if got is None:
        return {}, {}
    job = lab.jobs[name]
    try:
        cpu, mem = sum(job.cpu_times()[:2]), job.memory_info().rss
    except psutil.Error:
        return {}, got
    now, (last, before, pid) = time.time(), seen.get(name, (0, 0, None))
    seen[name] = (now, cpu, job.pid)
    row, times = {"mem": mem, "connection": got["busy"], "error": got["errors"], "workload": len(got["times"])}, sorted(got["times"])
    if pid == job.pid:
        row["cpu"] = round((cpu - before) / (now - last), 5)
    if times:
        row["latency-50"], row["latency-90"] = round(statistics.median(times), 6), round(times[min(int(len(times) * 0.9), len(times) - 1)], 6)
    if name == "orders":
        row["pool"] = got["taken"]
    if name == "broker":
        row["queue"] = got["waiting"]
    return row, got


def one(job: tuple[str, int, int]) -> dict:
    kind, seed, base = job
    plan, rng = FAULTS[kind], random.Random(f"{kind}{seed}")
    folder = Path(tempfile.mkdtemp(prefix="testbed_"))
    out = OUT / f"{kind}_{seed}"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    lab = Lab(base, folder, seed)
    try:
        rate, fault = [rng.uniform(14, 22)], plan["fault"](rng)
        shown = json.loads(json.dumps(fault))
        began = time.time()
        at, end, stop = began + 3 + BEFORE, began + 3 + BEFORE + DURING, began + 3 + BEFORE + DURING + AFTER
        rows, logs, spans, seen, on, off = [], [], [], {}, None, None
        usual = rate[0]
        with ThreadPoolExecutor(120) as people, ThreadPoolExecutor(len(NAMES)) as eyes:
            crowd = threading.Thread(target=load, args=(lab, rate, stop, rng, people, plan.get("items", 200)), daemon=True)
            crowd.start()
            time.sleep(3)
            list(eyes.map(lambda n: sample(lab, n, seen), NAMES))
            tick = time.time() + 1
            while tick < stop:
                time.sleep(max(tick - time.time(), 0))
                now = time.time()
                if on is None and now >= at:
                    on = now
                    if plan.get("kill"):
                        lab.stopped.add(plan["node"])
                        lab.jobs[plan["node"]].kill()
                    elif fault:
                        ask(lab.port(plan.get("put_on", plan["node"])), "/_fault", fault, 10)
                    if "second" in plan:
                        ask(lab.port(plan["second"][0]), "/_fault", dict(plan["second"][1]), 10)
                    rate[0] = usual * plan.get("surge", 1)
                if off is None and now >= end:
                    off, rate[0] = now, usual
                    lab.stopped.clear()
                    if plan["node"] and not plan.get("kill"):
                        ask(lab.port(plan.get("put_on", plan["node"])), "/_fault", dict(plan.get("undo", {})), 10)
                    if "second" in plan:
                        ask(lab.port(plan["second"][0]), "/_fault", {}, 10)
                row = {"time": round(now, 3)}
                for name, (found, got) in zip(NAMES, eyes.map(lambda n: sample(lab, n, seen), NAMES)):
                    row |= {f"{name}_{k}": v for k, v in found.items()}
                    logs += [dict(time=round(now, 3), service=name, level="ERROR", message=text, count=n) for text, n in got.get("events", {}).items()]
                    spans += [dict(trace=t, service=name, start=s, seconds=d, status=c) for t, s, d, c in got.get("spans", [])]
                rows.append(row)
                tick += 1
            crowd.join()
            people.shutdown(wait=False, cancel_futures=True)
    finally:
        lab.close()
        time.sleep(0.3)
        shutil.rmtree(folder, ignore_errors=True)
    columns = ["time"] + sorted({c for r in rows for c in r} - {"time"})
    with (out / "telemetry.csv").open("w", newline="", encoding="utf-8") as f:
        table = csv.DictWriter(f, columns)
        table.writeheader()
        table.writerows(rows)
    for file, found in (("logs.jsonl", logs), ("traces.jsonl", spans)):
        (out / file).write_text("".join(json.dumps(x) + "\n" for x in found), encoding="utf-8", newline="\n")
    truth = dict(run=out.name, kind=kind, seed=seed, node=plan["node"], also=plan.get("also", []), origin=plan["origin"], failure_class=plan["klass"], shows_in=plan["measure"], seen_at=plan.get("seen_at", "broker" if plan["measure"] == "queue" else plan["node"] or "gateway"), causal_chain=plan["chain"], fault=shown, second=plan.get("second"), surge=plan.get("surge", 1), items_asked_for=plan.get("items", 200), requests_per_second=round(usual, 2),
                 fault_on=round(on, 3), fault_off=round(off, 3), first_sample=rows[0]["time"], last_sample=rows[-1]["time"], restarts=lab.restarts, samples=len(rows), measured=True, telemetry_provenance="measured on the test system, not data of the original incident", evidence_level=5)
    (out / "truth.json").write_text(json.dumps(truth, indent=1), encoding="utf-8", newline="\n")
    return truth


def main() -> None:
    ask_for = argparse.ArgumentParser()
    ask_for.add_argument("--only", default=",".join(FAULTS))
    ask_for.add_argument("--seeds", default="1,2,3")
    ask_for.add_argument("--together", type=int, default=3)
    a = ask_for.parse_args()
    jobs = [(k, int(s)) for s in a.seeds.split(",") for k in a.only.split(",")]
    lanes: list[list] = [[] for _ in range(a.together)]
    for i, (k, s) in enumerate(jobs):
        lanes[i % a.together].append((k, s, 20100 + 20 * (i % a.together)))
    with ThreadPoolExecutor(a.together) as pool:
        for done in pool.map(lambda lane: [print(one(j)["run"], "done", flush=True) for j in lane], lanes):
            pass


if __name__ == "__main__":
    main()
