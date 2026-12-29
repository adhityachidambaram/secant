"""A service of round 2's recordings: the testbed's own service, with ways to go quiet, a registry that is asked when a call gets no answer, and six faults nothing before holds."""
from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TESTBED = next(p for p in (HERE.parent / "reconstructed_incidents/testbed", HERE.parent / "repo/SECANT_RESEARCH/reconstructed_incidents/testbed") if p.exists())
sys.path.insert(0, str(TESTBED))
import node  # noqa: E402
import service  # noqa: E402
from service import Refused, Server, handler  # noqa: E402


class Node(node.Node):
    registry = ""

    def __init__(self, name, base, folder, seed, about):
        super().__init__(name, base, folder, seed, about)
        self.registry = about.get("registry") or ""
        self.stuck, self.ballast = 0, None

    def set_fault(self, fault: dict):
        super().set_fault(fault)
        if size := fault.get("ballast_mb"):
            self.ballast = bytearray(size << 20)
            self.ballast[::4096] = b"x" * len(range(0, len(self.ballast), 4096))
        if after := fault.get("dies_after"):  # up for a moment, then killed again
            threading.Timer(after, lambda: service.os._exit(137)).start()

    def turns_away(self) -> bool:
        """Before anything of the request is written down: the caller sees a closed line, this service sees nothing."""
        return self.rng.random() < self.fault.get("shed", 0)

    def call(self, other: str, path: str, trace: str) -> dict:
        if self.fault.get("no_names"):
            time.sleep(0.02)
            raise Refused(504, self.words(other, 504, "gaierror: temporary failure in name resolution"))
        try:
            return super().call(other, path, trace)
        except Refused as why:
            if why.status == 504 and self.registry and self.name != self.registry:  # no answer: ask again where it lives
                try:
                    service.Service.call(self, self.registry, f"/where/{service.NAMES.index(other)}", trace)
                except Refused:
                    pass
            raise

    def work_on(self, path: str, trace: str, key: str) -> dict:
        f = self.fault
        if lines := f.get("flood"):  # every request writes hundreds of lines and waits for them
            for i in range(lines):
                self.note("INFO audit record written")
            time.sleep(f["flood_wait"] * self.rng.uniform(0.7, 1.3))
        if every := f.get("keeps_one_in"):  # now and then a request never gives its worker back, until none is left
            with self.lock:
                if self.stuck < 8 and self.rng.randrange(every) == 0:
                    self.stuck += 1
                full = self.stuck >= 8
            if full or self.rng.random() < self.stuck / 12:
                time.sleep(service.WAIT * 1.4)
        if (most := f.get("too_large")) and path.rpartition("/")[2].isdigit() and int(path.rpartition("/")[2]) > most:
            raise Refused(413, "request entity too large")
        if swap := f.get("swap"):
            time.sleep(self.work * swap * self.rng.uniform(0.3, 1.7))
        return super().work_on(path, trace, key)


def quiet(made: type, n: Node) -> type:
    class Handler(made):
        def do_GET(self):
            if self.path != "/_stats" and n.turns_away():
                self.close_connection = True
                self.connection.close()
                return None
            return super().do_GET()
    return Handler


def main() -> None:
    name, base, folder, seed = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
    about = json.loads((folder / "system.json").read_text(encoding="utf-8"))
    service.NAMES = tuple(about["names"])
    n = Node(name, base, folder, seed, about)
    Server(("127.0.0.1", base + service.NAMES.index(name)), quiet(handler(n), n)).serve_forever()


if __name__ == "__main__":
    main()
