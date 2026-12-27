"""One service of a drawn system, run as its own process. Whom it calls, how it words its errors and whether it passes them on comes from system.json.

python node.py <name> <port of the first service> <folder> <seed>"""
from __future__ import annotations

import json
import os
import queue
import re
import sqlite3
import sys
import threading
import time
from pathlib import Path

import service
from service import TOP, Refused, Server, Service, handler

BUGS = ("TypeError: unsupported operand type(s) for +: 'int' and 'NoneType'", "KeyError: 'currency'", "IndexError: list index out of range", "NullPointerException: value is null", "ValueError: could not convert string to float: ''")


class Node(Service):
    def __init__(self, name: str, base: int, folder: Path, seed: int, about: dict):
        super().__init__(name, base, folder / name, seed)
        self.calls, self.kind, self.says, self.role = about["calls"][name], about["kinds"][name], about["says"][name], about["roles"][name]
        self.turn = threading.Lock()
        self.note(f"INFO {name} started, listening on port {base + service.NAMES.index(name)}")

    def call(self, other: str, path: str, trace: str) -> dict:
        if self.fault.get("churn"):  # a new connection for every call, never one kept from before
            try:
                while True:
                    self.pools[other].get_nowait().close()
            except queue.Empty:
                pass
        if self.fault.get("wrong_address") == other:
            time.sleep(0.05)
            raise Refused(504, self.words(other, 504, "ConnectionRefusedError"))
        if other in self.fault.get("impatient", ()):
            time.sleep(0.004)
            raise Refused(504, self.words(other, 504, "TimeoutError"))
        if bloat := self.fault.get("bloat"):  # megabytes of request built for every call
            json.dumps({"items": "x" * bloat})
        if lookup := self.fault.get("lookup"):  # waits before every call, as a slow name lookup makes it wait
            time.sleep(lookup * self.rng.uniform(0.7, 1.3))
        try:
            if self.fault.get("one_conn"):  # one call at a time to each callee; the rest wait in line
                with self.__dict__.setdefault("one_conn_locks", {}).setdefault(other, threading.Lock()):
                    reply = super().call(other, path, trace)
            for _ in range(0 if self.fault.get("one_conn") else self.fault.get("repeat", 1)):
                reply = super().call(other, path, trace)
        except Refused as why:
            found = re.search(rf"^{re.escape(other)} (?:answered \d+: |gave no answer: )(.*)", str(why))
            raise Refused(why.status, self.words(other, why.status, found[1] if found else str(why))) from why
        if "ok" not in reply:
            raise Refused(500, self.words(other, 500, "KeyError: 'ok'"))
        if "rows" in reply and reply["rows"] is None:  # the store answered, with nothing to read
            raise Refused(500, self.words(other, 500, "TypeError: 'NoneType' object is not iterable"))
        return reply

    def sql(self, text: str, *values) -> list:
        """The store's own disk must not be the slowest part of the system, or it fails before anything is broken."""
        if not hasattr(self.local, "con"):
            super().sql("PRAGMA synchronous = OFF")
        if disk := self.fault.get("disk"):  # every query waits on the disk
            time.sleep(disk * self.rng.uniform(0.7, 1.3))
        if self.fault.get("full") and not getattr(self.local, "full", False):
            self.local.full = True
            super().sql(f"PRAGMA max_page_count = {super().sql('PRAGMA page_count')[0][0]}")
        return super().sql(text, *values)

    def words(self, other: str, status: int, what: str) -> str:
        return self.says["error"].format(other=other, status=status, what=what[:100] if self.says["quotes"] else "see trace")

    def answer(self, path: str, trace: str, key: str) -> dict:
        if limit := self.fault.get("queue"):  # turned away when more than `limit` are already in progress
            gate = self.__dict__.setdefault("queue_gate", threading.BoundedSemaphore(limit))
            if not gate.acquire(blocking=False):
                raise Refused(503, "server busy, request queue full")
            try:
                return self._answer(path, trace, key)
            finally:
                gate.release()
        return self._answer(path, trace, key)

    def _answer(self, path: str, trace: str, key: str) -> dict:
        if not self.fault.get("one_at_a_time"):
            found = self.work_on(path, trace, key)
        else:
            with self.turn:
                time.sleep(self.fault["one_at_a_time"])
                found = self.work_on(path, trace, key)
        if self.rng.random() < self.fault.get("cut", 0):  # the answer breaks off before its content
            return {}
        if self.fault.get("pad") and found:
            found = {**found, "pad": "x" * self.fault["pad"]}
        return {} if self.fault.get("empty") else found

    def work_on(self, path: str, trace: str, key: str) -> dict:
        f = self.fault
        time.sleep(self.work * self.rng.uniform(0.7, 1.5) + f.get("slow", 0) * self.rng.uniform(0.7, 1.3))
        if self.rng.random() < f.get("hang", 0):
            time.sleep(service.WAIT * 1.5)
        if (cycle := f.get("flap")) and time.time() % (2 * cycle) < cycle:
            raise Refused(503, "service unavailable")
        if (every := f.get("every")) and (into := time.time() % every) < f["pause"]:  # everything waits while the pause lasts
            time.sleep(f["pause"] - into)
        if f.get("convoy") and self.rng.random() < f["convoy"]:  # one shared lock, held for a moment
            with self.__dict__.setdefault("convoy_lock", threading.Lock()):
                time.sleep(f["convoy_hold"])
        if size := f.get("reparse"):  # the settings file, read and parsed again
            json.loads(json.dumps({"settings": list(range(size))}))
        if f.get("cert") and self.rng.random() < f["cert"]:
            raise Refused(502, "TLS handshake failed: certificate has expired")
        if (poison := f.get("poison")) is not None and path.rpartition("/")[2].isdigit() and int(path.rpartition("/")[2]) % 50 == poison:
            raise Refused(500, "ValueError: malformed record")
        if grow := f.get("grow"):  # memory climbs until the service is killed, then it starts again
            self.leaked.append(bytearray(grow << 20))
            self.leaked[-1][::4096] = b"x" * len(range(0, grow << 20, 4096))
            if len(self.leaked) * grow >= f["limit"]:
                os._exit(9)
        if size := f.get("spike_mb"):  # tens of megabytes, touched page by page, then given back
            taken = bytearray(size << 20)
            taken[::4096] = b"x" * len(range(0, len(taken), 4096))
            del taken
        if spin := f.get("spin"):  # the processor kept busy, for nothing
            end = time.perf_counter() + spin
            while time.perf_counter() < end:
                pass
        if self.rng.random() < f.get("spike_share", 0):  # now and then, a very slow request
            time.sleep(f["spike"])
        if (copies := f.get("copies")) and self.rng.randrange(copies) == 0:  # this request went to the slow copy
            time.sleep(f["replica"] * self.rng.uniform(0.7, 1.3))
        if scan := f.get("scan"):  # the list grows with every request, and every request walks all of it
            self.walked = getattr(self, "walked", 0) + scan
            sum(i % 7 for i in range(self.walked))
        for _ in range(f.get("spam", 0)):
            self.note("WARN cache refresh slow, retrying")
        if warm := f.get("warm"):  # slow at first, a little faster each second, until back to normal
            self.warm_from = getattr(self, "warm_from", None) or time.time()
            if (left := 1 - (time.time() - self.warm_from) / f["warm_for"]) > 0:
                time.sleep(warm * left)
        for _ in range(f.get("threads", 0)):  # a thread left behind that never ends
            threading.Thread(target=time.sleep, args=(3600,), daemon=True).start()
        if creep := f.get("creep"):
            self.creep_from = getattr(self, "creep_from", None) or time.time()
            time.sleep(creep * (time.time() - self.creep_from))
        if "pattern" in f:
            re.match(f["pattern"], "a" * f["length"] + "!")
        if "leak" in f:
            self.leaked.append(os.urandom(1024) * f["leak"])
        if self.rng.random() < f.get("crash", 0):
            os._exit(3)
        if time.time() > f.get("expires", TOP):
            raise Refused(401, "signing credential has expired")
        if self.rng.random() < f.get("refuse", 0):
            raise Refused(429, "too many requests")
        if self.rng.random() < f.get("bug", 0):
            raise Refused(500, BUGS[f["which"]])
        if self.rng.random() < self.says["everyday"]:
            self.note("WARN cache entry missing, read again")
        if self.role == "store":
            return self.with_slot(lambda: self.read_or_write(int(path.rpartition("/")[2]), key))
        twice = (every := f.get("stampede")) and time.time() % every < 1.0  # the cache just emptied: ask everything twice
        for other, share, tries in self.calls * (2 if twice else f.get("fan_out", 1)):
            if self.rng.random() >= share and not f.get("fan_out"):
                continue
            for attempt in range(f.get("tries", tries)):
                try:
                    self.call(other, path if self.role != "front" else f"/ask/{path.rpartition('/')[2]}", trace)
                    break
                except Refused as why:
                    if attempt + 1 < f.get("tries", tries):
                        time.sleep(f.get("pause", 0.03 * 2 ** attempt))
                    elif self.says["passes_on"]:
                        raise
                    else:
                        self.note(f"WARN {why}")
        return {"ok": True}

    def read_or_write(self, item: int, key: str) -> dict:
        if key != "good":
            raise Refused(403, "permission denied for this key")
        try:
            if (hot := self.fault.get("hot")) is not None and item % 10 == hot:  # a held row
                time.sleep(self.fault["hold"] * self.rng.uniform(0.7, 1.3))
            if item % 2:
                self.sql("SELECT price, left_over FROM items WHERE id = ?", item % 200)
                if self.rng.random() < self.fault.get("bad_rows", 0):
                    return {"ok": True, "rows": None}
            else:
                time.sleep(self.fault.get("slow_writes", 0) * self.rng.uniform(0.7, 1.3))
                if self.rng.random() < self.fault.get("deadlock", 0):  # two writes wait for each other until one is given up
                    time.sleep(self.fault["held"])
                    raise Refused(500, "database: deadlock detected, transaction rolled back")
                if self.fault.get("write_errors") and self.rng.random() < self.fault["write_errors"]:  # drawn only for this kind, so other kinds keep their draws
                    raise sqlite3.OperationalError("disk I/O error")
                self.sql("INSERT INTO orders (id, item) SELECT coalesce(max(id), 0) + 1, ? FROM orders", item % 200)
            return {"ok": True}
        except sqlite3.Error as why:
            raise Refused(500, f"database: {why}") from why


def main() -> None:
    name, base, folder, seed = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
    about = json.loads((folder / "system.json").read_text(encoding="utf-8"))
    service.NAMES = tuple(about["names"])
    Server(("127.0.0.1", base + service.NAMES.index(name)), handler(Node(name, base, folder, seed, about))).serve_forever()


if __name__ == "__main__":
    main()
