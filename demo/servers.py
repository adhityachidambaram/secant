"""Six made-up servers for the demonstration, so that the map and the signals have something to show. Every number here is invented and the console says so.

They send through the same store a real collector fills, six hours of history first and then a reading every ten seconds. A visitor can break one;
what Secant notices and what it answers is real."""
from __future__ import annotations

import logging
import math
import random
import threading
import time

from fastapi import FastAPI

from service.review import Refused
from service.security import Person

log = logging.getLogger("secant.demo")
EVERY, HISTORY, NOTE = 10, 6 * 3600, "Made up for the demonstration"
#                 kind, what it needs, usual (cpu, mem, disk, latency in ms, traffic in B/s)
SERVERS: dict[str, tuple[str, tuple[str, ...], tuple[float, float, float, float, float]]] = {
    "orders-db": ("database", (), (22, 61, 58, 6, 2.4e6)),
    "queue-1": ("other", (), (9, 34, 41, 3, 9e5)),
    "api-1": ("container", ("orders-db", "queue-1"), (31, 47, 33, 28, 3.1e6)),
    "worker-1": ("virtual machine", ("orders-db", "queue-1"), (44, 52, 47, 9, 1.1e6)),
    "web-1": ("server", ("api-1",), (18, 39, 36, 41, 4.2e6)),
    "web-2": ("server", ("api-1",), (17, 41, 35, 43, 4.0e6)),
}
MEASURES = ("cpu", "mem", "disk", "latency", "net-in")
# what a button says, what it means, which server is really at fault, and by how much whose readings change
FAULTS: dict[str, tuple[str, str, str, dict[str, dict[str, float]]]] = {
    "slow-db": ("The orders database slows down", "Its processor is full, and everything that waits for it gets slower.", "orders-db",
                {"orders-db": {"cpu": 4.2, "latency": 14}, "api-1": {"latency": 6}, "worker-1": {"latency": 5}, "web-1": {"latency": 4}, "web-2": {"latency": 4}}),
    "busy-worker": ("The worker runs hot", "Its processor is full. Nothing else needs it.", "worker-1", {"worker-1": {"cpu": 2.2, "latency": 7}}),
    "queue-gone": ("The queue falls silent", "It sends no reading any more.", "queue-1", {}),
}


class SampleServers:
    def __init__(self, app: FastAPI, who: Person, seed: int, now: float | None = None) -> None:
        self.app, self.rnd, self.fault = app, random.Random(seed), None
        self.ids: dict[str, int] = {}
        self._stopping = threading.Event()
        for name, (kind, _, _) in SERVERS.items():
            self.ids[name] = app.state.servers.add(name, kind, NOTE, who)["asset"]["id"]
        for name, (_, uses, _) in SERVERS.items():
            app.state.servers.link(self.ids[name], [self.ids[u] for u in uses], who)
        now = now or time.time()
        for name in SERVERS:
            app.state.readings.add(self.ids[name], [r for i in range(HISTORY // 30) for r in self._read(name, now - HISTORY + i * 30)])

    def _read(self, name: str, at: float) -> list[tuple[str, float, float]]:
        wave, change = 1 + 0.12 * math.sin(at / 2700 + self.ids[name]), FAULTS[self.fault][3].get(name, {}) if self.fault else {}
        out = []
        for m, usual in zip(MEASURES, SERVERS[name][2]):
            spread = {"mem": 0.006, "disk": 0.0004}.get(m, 0.07)
            v = usual * (wave if m not in ("mem", "disk") else 1) * (1 + self.rnd.gauss(0, spread)) * change.get(m, 1)
            out.append((m, at, round(min(v, 99.4) if m in ("cpu", "mem", "disk") else v, 3)))
        return out

    def send(self, now: float) -> None:
        for name, asset in self.ids.items():
            if not (self.fault == "queue-gone" and name == "queue-1"):
                self.app.state.readings.add(asset, self._read(name, now))

    def start(self) -> None:
        threading.Thread(target=self._go, name="demo-servers", daemon=True).start()

    def stop(self) -> None:
        self._stopping.set()

    def _go(self) -> None:
        while not self._stopping.wait(EVERY):
            try:
                self.send(time.time())
            except Exception:  # the next reading comes all the same
                log.exception("a made-up reading was lost")

    def about(self) -> dict:
        return dict(now=self.fault, faults=[dict(id=k, title=title, what=what, culprit=culprit) for k, (title, what, culprit, _) in FAULTS.items()])

    def break_it(self, fault: str) -> dict:
        if fault not in (*FAULTS, "none"):
            raise Refused(404, "no such fault")
        self.fault = None if fault == "none" else fault
        return self.about()
