"""Does the service keep up when many servers send, several people look and an investigation runs, all at once?

A real service is started on a folder of its own that already holds a day of made-up readings. Every server sends its 13 measures every 10 seconds, every
reader asks for what the open pages ask for, once a second, and one practice incident is investigated in the middle. Then the service is killed the hard way
and started again, and every collector sends what it kept meanwhile, all in the same moment.

python -m bench.load --out docs/results/load.json          about a minute and a half for each number of servers
python -m bench.load --write                                fills the table of docs/live_signals.md from that file"""
from __future__ import annotations

import argparse
import http.client
import json
import os
import platform
import random
import signal
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from bench.signals import put
from service.app import create_app, new_user
from service.database import Database
from service.readings import MEASURES, Readings
from service.security import AuditLog, Person
from service.settings import Settings

ROOT = Path(__file__).resolve().parent.parent
RESULT, PAGE = ROOT / "docs" / "results" / "load.json", ROOT / "docs" / "live_signals.md"
EVERY, READERS, PASSWORD = 10, 5, "only-for-this-measurement"
ASKED = ("/api/assets", "/api/signals?limit=60", "/api/incidents", "/api/runs?limit=60", "/api/notifications")


class Service:
    def __init__(self, data: Path) -> None:
        with socket.create_server(("127.0.0.1", 0)) as free:
            self.port = free.getsockname()[1]
        self.data, self.process = data, None

    def start(self) -> float:
        begun = time.perf_counter()
        self.process = subprocess.Popen([sys.executable, "-m", "service", "serve", "--port", str(self.port)], cwd=ROOT, env=os.environ | dict(SECANT_DATA=str(self.data), PYTHONDONTWRITEBYTECODE="1"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        while self.ask("GET", "/api/health")[0] != 200:
            if self.process.poll() is not None or time.perf_counter() - begun > 60:
                raise RuntimeError("the service did not start")
            time.sleep(0.05)
        return time.perf_counter() - begun

    def ask(self, method: str, path: str, body: object = None, headers: dict | None = None) -> tuple[int, float, bytes, http.client.HTTPMessage | None]:
        """Status, seconds, answer. 0 stands for no answer at all."""
        begun, con = time.perf_counter(), http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            con.request(method, path, None if body is None else json.dumps(body), {"content-type": "application/json", **(headers or {})})
            answer = con.getresponse()
            said = answer.read()
            return answer.status, time.perf_counter() - begun, said, answer.headers
        except OSError:
            return 0, time.perf_counter() - begun, b"", None
        finally:
            con.close()

    def used(self) -> tuple[float, float]:
        """Seconds of processor so far, and MB of memory now. Only Linux tells."""
        try:
            fields, held = Path(f"/proc/{self.process.pid}/stat").read_text().rsplit(")", 1)[1].split(), Path(f"/proc/{self.process.pid}/status").read_text()
            return (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK"), int(held.split("VmRSS:")[1].split()[0]) / 1024
        except (OSError, IndexError):
            return float("nan"), float("nan")


def furnish(data: Path, servers: int, hours: float) -> list[str]:
    """An account, servers with their keys, and a past of quiet readings."""
    app = create_app(Settings(data=data, hosts=["127.0.0.1"], level=2, signal_seconds=0))
    new_user(app.state.db, app.state.audit, "ada", "admin", PASSWORD, "bench")
    keys = [app.state.servers.add(f"server-{i:03}", "server", "", Person(1, "ada", "admin"))["key"] for i in range(servers)]
    store, now, rnd = Readings(data / "readings.db"), time.time(), random.Random(7)
    noise = [rnd.gauss(0, 0.02) for _ in range(997)]
    with store.open() as con:
        con.execute("BEGIN")
        for asset in range(1, servers + 1):
            for k, m in enumerate(sorted(MEASURES)):
                con.executemany("INSERT INTO raw VALUES (?, ?, ?, ?)", ((asset, m, now - i * EVERY, 30 * (1 + noise[(i * 7 + asset + k) % 997])) for i in range(1, int(hours * 3600 / EVERY))))
        con.execute("COMMIT")
    return keys


def reading(at: float, rnd: random.Random) -> list[dict]:
    return [dict(measure=m, at=at, value=30 * (1 + rnd.gauss(0, 0.02))) for m in sorted(MEASURES)]


def measure(servers: int, seconds: float, hours: float = 24) -> dict:
    with tempfile.TemporaryDirectory(prefix="secant-load-") as folder:
        data = Path(folder) / "data"
        keys, service = furnish(data, servers, hours), Service(data)
        service.start()
        try:
            return dict(servers=servers, seconds=seconds, **_busy(service, keys, seconds), **_killed(service, keys))
        finally:
            service.process.kill()
            service.process.wait()


def _busy(service: Service, keys: list[str], seconds: float) -> dict:
    status, _, said, headers = service.ask("POST", "/api/session", dict(name="ada", password=PASSWORD))
    if status != 200:
        raise RuntimeError(f"could not sign in: {status}")
    signed = {"cookie": headers["set-cookie"].split(";")[0], "x-csrf-token": json.loads(said)["csrf"]}
    sent, read, refused, lock, end = [], [], [], threading.Lock(), time.perf_counter() + seconds

    def keep(into: list, status: int, took: float, what: str) -> None:
        with lock:
            into.append(took)
            if status != 200:
                refused.append(f"{what}: {status}")

    def server(i: int) -> None:
        rnd = random.Random(i)
        time.sleep(rnd.random() * min(EVERY, seconds / 2))
        while time.perf_counter() < end:
            status, took, *_ = service.ask("POST", "/api/collect", dict(readings=reading(time.time(), rnd)), {"authorization": f"Bearer {keys[i]}"})
            keep(sent, status, took, "collect")
            time.sleep(max(0.0, EVERY - took))

    def reader() -> None:
        while time.perf_counter() < end:
            for path in ASKED:
                status, took, *_ = service.ask("GET", path, headers=signed)
                keep(read, status, took, path)
            time.sleep(1)

    before, _ = service.used()
    threads = [threading.Thread(target=server, args=[i], daemon=True) for i in range(len(keys))] + [threading.Thread(target=reader, daemon=True) for _ in range(READERS)]
    for t in threads:
        t.start()
    time.sleep(seconds / 3)
    begun, run = time.perf_counter(), json.loads(service.ask("POST", "/api/examples/full_03_sql_error", {}, signed)[2])
    while (state := json.loads(service.ask("GET", f"/api/runs/{run['id']}", headers=signed)[2])["state"]) in ("queued", "running"):
        time.sleep(0.1)
    investigated = time.perf_counter() - begun
    for t in threads:
        t.join(seconds + 60)
    after, held = service.used()
    return dict(sent=len(sent), **_spread("collect", sent), asked=len(read), **_spread("page", read), refused=refused[:10], refused_all=len(refused), run=state, run_seconds=round(investigated, 2),
                processor_pct=round(100 * (after - before) / seconds, 1), memory_mb=round(held))


def _spread(name: str, took: list[float]) -> dict:
    ranked = sorted(took)
    return {f"{name}_middle_ms": round(1000 * statistics.median(ranked), 1), f"{name}_p95_ms": round(1000 * ranked[int(0.95 * (len(ranked) - 1))], 1), f"{name}_slowest_ms": round(1000 * ranked[-1], 1)}


def _killed(service: Service, keys: list[str]) -> dict:
    """Killed without a warning and started again; then every collector sends its last five minutes at once. Nothing it was told is safe may be missing."""
    stamp, taken = time.time(), []
    rows = [r for i in range(30) for r in reading(stamp - 300 + 10 * i, random.Random(i))]
    for key in keys:
        if service.ask("POST", "/api/collect", dict(readings=[dict(measure="cpu", at=stamp, value=42.0)]), {"authorization": f"Bearer {key}"})[0] == 200:
            taken.append(key)
    service.process.send_signal(signal.SIGKILL if hasattr(signal, "SIGKILL") else signal.SIGTERM)
    service.process.wait()
    again = service.start()
    said: list[tuple[int, float]] = []

    def catch_up(key: str) -> None:
        said.append(service.ask("POST", "/api/collect", dict(readings=rows), {"authorization": f"Bearer {key}"})[:2])
    threads, begun = [threading.Thread(target=catch_up, args=[key]) for key in keys], time.perf_counter()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    whole = time.perf_counter() - begun
    with Readings(service.data / "readings.db").open() as con:
        safe = con.execute("SELECT COUNT(*) FROM raw WHERE measure = 'cpu' AND at = ? AND value = 42.0", [stamp]).fetchone()[0]
        caught = con.execute("SELECT COUNT(*) FROM raw WHERE at BETWEEN ? AND ? AND at IN (SELECT value FROM json_each(?))", [stamp - 301, stamp, json.dumps(sorted({r["at"] for r in rows}))]).fetchone()[0]
        sound = con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    db = Database(service.data / "secant.db")
    with db.read() as con:
        sound = sound and con.execute("PRAGMA integrity_check").fetchone()[0] == "ok" and AuditLog(service.data / "audit.key").first_broken_line(con) is None
    return dict(sound=sound, back_after_seconds=round(again, 2), said_safe=len(taken), still_there=safe, caught_up_seconds=round(whole, 2), caught_up=caught, sent_to_catch_up=len(rows) * len(keys), catch_up_refused=sum(s != 200 for s, _ in said))


def tables(found: dict) -> dict[str, str]:
    head = "| Servers | Readings a second | A collector waits | A page waits | Investigation meanwhile | Processor | Memory |\n|---|---|---|---|---|---|---|\n"
    busy = "".join(f"| {r['servers']} | {r['servers'] * len(MEASURES) / EVERY:.0f} | {r['collect_middle_ms']:.0f} ms, 95 in 100 under {r['collect_p95_ms']:.0f}, slowest {r['collect_slowest_ms']:,.0f} | {r['page_middle_ms']:.0f} ms, 95 in 100 under {r['page_p95_ms']:.0f}, slowest {r['page_slowest_ms']:,.0f} | {r['run_seconds']:.1f} s | {r['processor_pct']:.0f}% of one core | {r['memory_mb']} MB |\n" for r in found["rows"]).rstrip()
    back = "| Servers | Answers again after | Readings it had said were safe | Everybody catches up at once |\n|---|---|---|---|\n" + "".join(
        f"| {r['servers']} | {r['back_after_seconds']:.1f} s | {r['still_there']} of {r['said_safe']} still there | {r['caught_up']:,} of {r['sent_to_catch_up']:,} readings in {r['caught_up_seconds']:.1f} s |\n" for r in found["rows"]).rstrip()
    return {"load": head + busy, "load-killed": back}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--servers", type=int, nargs="+", default=[5, 20, 50])
    ap.add_argument("--seconds", type=int, default=45)
    ap.add_argument("--out", type=Path, default=RESULT)
    ap.add_argument("--write", action="store_true", help="fill the tables of docs/live_signals.md, measure nothing")
    a = ap.parse_args()
    if a.write:
        PAGE.write_text(put(PAGE.read_text(encoding="utf-8"), tables(json.loads(RESULT.read_text(encoding="utf-8")))), encoding="utf-8", newline="\n")
        return
    rows = []
    for n in a.servers:
        rows.append(measure(n, a.seconds))
        print(json.dumps(rows[-1]), flush=True)
    a.out.write_text(json.dumps(dict(computer=f"{os.cpu_count()} cores, {platform.system()}, Python {platform.python_version()}", readers=READERS, rows=rows), indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
