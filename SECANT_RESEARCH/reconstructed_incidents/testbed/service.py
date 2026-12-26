"""One small service of the test system, run as its own process. What it does wrong under a fault really happens: the lock is a database lock,
the leak is memory, the crash ends the process. Only this lab may switch faults on; Secant never talks to it.

python service.py <name> <port of the first service> <folder> <seed>"""
from __future__ import annotations

import json
import os
import queue
import random
import re
import sqlite3
import sys
import threading
import time
from collections import Counter
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

NAMES = ("gateway", "auth", "catalog", "cache", "orders", "payments", "stock", "broker", "worker", "db", "bank")
WAIT = 2.0
TOP = 2_147_483_647


class Refused(Exception):
    def __init__(self, status: int, text: str):
        super().__init__(text)
        self.status = status


class Service:
    def __init__(self, name: str, base: int, folder: Path, seed: int):
        self.name, self.base, self.folder, self.rng = name, base, folder, random.Random(f"{name}{seed}")
        self.fault: dict = {}
        self.lock, self.times, self.errors, self.busy, self.events, self.spans = threading.Lock(), [], 0, 0, Counter(), []
        self.pools = {n: queue.LifoQueue() for n in NAMES}
        self.slots, self.taken = threading.BoundedSemaphore(8), 0
        self.kept, self.items, self.work = {}, queue.Queue(), self.rng.uniform(0.002, 0.006)
        self.leaked: list[bytes] = []
        self.local = threading.local()

    def call(self, other: str, path: str, trace: str) -> dict:
        try:
            line = self.pools[other].get_nowait()
        except queue.Empty:
            line = HTTPConnection("127.0.0.1", self.base + NAMES.index(other), timeout=WAIT)
        try:
            line.request("GET", path, headers={"X-Trace": trace, "X-Key": self.fault.get("key", "good")})
            answer = line.getresponse()
            body = answer.read()
        except (OSError, HTTPException) as why:
            line.close()
            raise Refused(504, f"{other} gave no answer: {type(why).__name__}") from why
        self.pools[other].put(line)
        if answer.status >= 400:
            raise Refused(502 if answer.status >= 500 else answer.status, f"{other} answered {answer.status}: {json.loads(body).get('error', '')[:120]}")
        return json.loads(body)

    def sql(self, text: str, *values) -> list:
        if not hasattr(self.local, "con"):
            self.local.con = sqlite3.connect(self.folder / "shop.db", timeout=WAIT, isolation_level=None)
        return self.local.con.execute(text, values).fetchall()

    def with_slot(self, work):
        """A database connection from a pool of eight."""
        if not self.slots.acquire(timeout=WAIT):
            raise Refused(503, "no free database connection")
        with self.lock:
            self.taken += 1
        try:
            found = work()
            time.sleep(self.fault.get("hold", 0))
            return found
        finally:
            with self.lock:
                self.taken -= 1
            self.slots.release()

    def answer(self, path: str, trace: str, key: str) -> dict:
        time.sleep(self.work * self.rng.uniform(0.7, 1.5) + self.fault.get("slow", 0) * self.rng.uniform(0.7, 1.3))
        what, _, item = path.strip("/").partition("/")
        return getattr(self, f"do_{self.name}")(what, item, trace, key)

    def do_gateway(self, what, item, trace, key):
        self.call("auth", "/check", trace)
        return self.call(*(("orders", f"/buy/{item}") if what == "buy" else ("catalog", f"/show/{item}")), trace)

    def do_auth(self, what, item, trace, key):
        if "pattern" in self.fault:
            re.match(self.fault["pattern"], "a" * self.fault["length"] + "!")
        if time.time() > self.fault.get("expires", TOP):
            raise Refused(401, "signing credential has expired")
        return {"ok": True}

    def do_catalog(self, what, item, trace, key):
        if "leak" in self.fault:
            self.leaked.append(os.urandom(1024) * self.fault["leak"])
        return self.call("cache", f"/get/{item}", trace)

    def do_cache(self, what, item, trace, key):
        found = self.kept.get(item)
        if found and found[0] > time.time():
            return found[1]
        value = self.call("db", f"/price/{item}", trace)
        self.kept[item] = (time.time() + self.fault.get("ttl", 30), value)
        return value

    def do_orders(self, what, item, trace, key):
        self.call("stock", f"/take/{item}", trace)
        self.call("payments", "/pay", trace)
        self.with_slot(lambda: self.call("db", f"/order/{item}", trace))
        return self.call("broker", f"/put/{item}", trace)

    def do_payments(self, what, item, trace, key):
        for attempt in range(tries := self.fault.get("tries", 3)):
            try:
                return self.call("bank", "/charge", trace)
            except Refused:
                if attempt == tries - 1:
                    raise
                time.sleep(self.fault.get("pause", 0.05 * 2 ** attempt))

    def do_stock(self, what, item, trace, key):
        return self.call("db", f"/stock/{item}", trace)

    def do_bank(self, what, item, trace, key):
        if self.rng.random() < self.fault.get("refuse", 0):
            raise Refused(429, "too many requests")
        return {"ok": True}

    def do_broker(self, what, item, trace, key):
        if what == "put":
            self.items.put(item)
        elif what == "back":
            self.items.put(item)
        else:
            try:
                item = self.items.get(timeout=0.2)
                return {"item": None if item == self.fault.get("drop") else item}
            except queue.Empty:
                return {"item": None}
        return {"ok": True}

    def do_worker(self, what, item, trace, key):
        return {"ok": True}

    def do_db(self, what, item, trace, key):
        if key != "good":
            raise Refused(403, "permission denied for this key")
        row = int(item) % 200
        try:
            if what == "price":
                return {"price": self.sql("SELECT price FROM items WHERE id = ?", row)[0][0]}
            if what == "stock":
                return {"left": self.sql("SELECT left_over FROM items WHERE id = ?", row)[0][0]}
            if what == "done":
                self.sql("UPDATE orders SET done = 1 WHERE id = (SELECT max(id) FROM orders)")
                return {"ok": True}
            self.sql("INSERT INTO orders (id, item) SELECT coalesce(max(id), 0) + 1, ? FROM orders", row)
            return {"ok": True}
        except sqlite3.Error as why:
            raise Refused(500, f"database: {why}") from why

    def consume(self):
        """The worker's loop. A message that cannot be handled ends the process, and the message goes back first, as brokers do."""
        while True:
            try:
                item = self.call("broker", "/get", "")["item"]
                if item is None:
                    continue
                if item.startswith("bad"):
                    self.call("broker", f"/back/{item}", "")
                    os._exit(3)
                started = time.perf_counter()
                self.call("db", f"/done/{item}", "")
                with self.lock:
                    self.times.append(time.perf_counter() - started)
            except Refused as why:
                self.note(str(why))
                time.sleep(0.1)

    def hold_lock(self):
        con = sqlite3.connect(self.folder / "shop.db", timeout=30, isolation_level=None)
        while seconds := self.fault.get("lock"):
            try:
                con.execute("BEGIN EXCLUSIVE")
                time.sleep(seconds)
                con.execute("COMMIT")
            except sqlite3.Error:
                pass
            time.sleep(0.03)
        con.close()

    def set_fault(self, fault: dict):
        if "expires_in" in fault:
            fault["expires"] = time.time() + fault.pop("expires_in")
        for statement in fault.pop("run", []):
            for _ in range(200):
                try:
                    self.sql(statement)
                    break
                except sqlite3.OperationalError as why:
                    if "locked" not in str(why):
                        raise
        if "put" in fault:
            self.items.put(fault.pop("put"))
        if not fault:
            self.leaked.clear()
        if "ttl" in fault:
            self.kept.clear()
        self.fault = fault
        if "lock" in fault:
            threading.Thread(target=self.hold_lock, daemon=True).start()

    def note(self, text: str):
        with self.lock:
            self.events[text] += 1

    def stats(self) -> dict:
        with self.lock:
            out = dict(times=self.times, errors=self.errors, busy=self.busy, taken=self.taken, waiting=self.items.qsize(), events=dict(self.events), spans=self.spans)
            self.times, self.errors, self.events, self.spans = [], 0, Counter(), []
        return out


def handler(service: Service):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        disable_nagle_algorithm = True

        def do_GET(self):
            if self.path == "/_stats":
                return self.reply(200, service.stats())
            trace, clock, start, status = self.headers.get("X-Trace", ""), time.time(), time.perf_counter(), 200
            with service.lock:
                service.busy += 1
            try:
                body = service.answer(self.path, trace, self.headers.get("X-Key", ""))
            except Refused as why:
                status, body = why.status, {"error": str(why)}
            took = time.perf_counter() - start
            with service.lock:
                service.busy -= 1
                if service.name != "worker" and self.path != "/get":
                    service.times.append(took)
                    service.errors += status >= 400
                if status >= 400:
                    service.events[body["error"]] += 1
                if trace.endswith("0"):
                    service.spans.append([trace, round(clock, 3), round(took, 4), status])
            if lag := service.fault.get("wire"):
                time.sleep(lag * service.rng.uniform(0.7, 1.3))
                if service.rng.random() < service.fault.get("lost", 0):
                    self.close_connection = True
                    return None
            return self.reply(status, body)

        def do_POST(self):
            service.set_fault(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.reply(200, {"ok": True})

        def reply(self, status: int, body: dict):
            data = json.dumps(body).encode()
            try:
                self.send_response(status)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except OSError:
                self.close_connection = True

        def log_message(self, *_):
            pass
    return Handler


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128

    def handle_error(self, request, client_address):
        pass


def main() -> None:
    name, base, folder, seed = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
    service = Service(name, base, folder, seed)
    if name == "worker":
        threading.Thread(target=service.consume, daemon=True).start()
    Server(("127.0.0.1", base + NAMES.index(name)), handler(service)).serve_forever()


if __name__ == "__main__":
    main()
