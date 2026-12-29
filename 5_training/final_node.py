"""A service of the final live test: the testbed's own service, plus six faults that no training data and no earlier test holds."""
from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "repo/SECANT_RESEARCH/reconstructed_incidents/testbed"))
import node  # noqa: E402
import service  # noqa: E402
from service import Refused, Server, handler  # noqa: E402


class Node(node.Node):
    def set_fault(self, fault: dict):
        super().set_fault(fault)
        if fault.get("job"):  # a job inside the same process, busy whatever the requests do
            def spin():
                while self.fault.get("job"):
                    end = time.perf_counter() + 0.05
                    while time.perf_counter() < end:
                        pass
                    time.sleep(self.fault.get("job_rest", 0))
            for _ in range(fault["job"]):
                threading.Thread(target=spin, daemon=True).start()

    def call(self, other: str, path: str, trace: str) -> dict:
        if self.fault.get("breaker") == other:  # its breaker stays open: it no longer asks at all
            raise Refused(503, f"circuit breaker for {other} is open, call not attempted")
        return super().call(other, path, trace)

    def work_on(self, path: str, trace: str, key: str) -> dict:
        f = self.fault
        if limit := f.get("handles"):  # one handle left open by every request, until there are none
            with self.lock:
                self.open = getattr(self, "open", 0) + 1
            if self.open > limit:
                raise Refused(500, "OSError: [Errno 24] Too many open files")
        if (tenant := f.get("tenant")) is not None and path.rpartition("/")[2].isdigit() and int(path.rpartition("/")[2]) % 5 == tenant:
            if f["tenant_fails"]:
                raise Refused(500, "LookupError: no plan found for this account")
            time.sleep(f["tenant_slow"] * self.rng.uniform(0.7, 1.3))
        if cap := f.get("cap"):  # so many requests a second and no more
            with self.lock:
                second = int(time.time())
                if getattr(self, "second", None) != second:
                    self.second, self.taken_now = second, 0
                self.taken_now += 1
                over = self.taken_now > cap
            if over:
                raise Refused(429, "quota exceeded for this second")
        return super().work_on(path, trace, key)


def main() -> None:
    name, base, folder, seed = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
    about = json.loads((folder / "system.json").read_text(encoding="utf-8"))
    service.NAMES = tuple(about["names"])
    Server(("127.0.0.1", base + service.NAMES.index(name)), handler(Node(name, base, folder, seed, about))).serve_forever()


if __name__ == "__main__":
    main()
