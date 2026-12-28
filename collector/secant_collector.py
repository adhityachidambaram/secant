#!/usr/bin/env python3
"""Sends a few numbers about this computer to Secant, every few seconds. It only reads, needs no administrator, and takes no orders from anybody.

  SECANT_URL=http://localhost:8460 SECANT_COLLECTOR_KEY=sck_... python secant_collector.py
  python secant_collector.py --show          print what would be sent, and send nothing

One file, nothing to install: Python 3.9 or newer. On Linux it reads /proc; on Windows it asks the system for processor, memory and disk.
What it sends: names of measures, times and numbers. No file, no process name, no address and no user name leaves this computer."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import sys
import time
import urllib.error
import urllib.request
from collections import deque
from pathlib import Path
from urllib.parse import urlsplit

PROC = Path("/proc")
MOST_KEPT = 20_000  # readings that could not be sent yet: about an hour and a half
AT_ONCE = 500
_REAL = ("ext2", "ext3", "ext4", "xfs", "btrfs", "zfs", "f2fs", "ntfs", "ntfs3", "vfat", "exfat", "apfs", "overlay")


# Linux ------------------------------------------------------------------------------------------------------------------------------------
def linux_counters() -> dict[str, float]:
    """Numbers that only ever grow; two of them a while apart make a rate."""
    cpu = [float(x) for x in (PROC / "stat").read_text().splitlines()[0].split()[1:9]]
    out = {"cpu.all": sum(cpu), "cpu.idle": cpu[3] + cpu[4]}
    disks = {n.name for n in Path("/sys/block").iterdir() if not n.name.startswith(("loop", "ram", "zram", "dm-", "md"))} if Path("/sys/block").is_dir() else set()
    read = written = 0.0
    for line in (PROC / "diskstats").read_text().splitlines() if (PROC / "diskstats").exists() else []:
        part = line.split()
        if len(part) > 9 and part[2] in disks:
            read, written = read + float(part[5]) * 512, written + float(part[9]) * 512
    out |= {"disk-read": read, "disk-write": written}
    got = sent = bad = 0.0
    for line in (PROC / "net" / "dev").read_text().splitlines()[2:]:
        name, _, rest = line.partition(":")
        n = rest.split()
        if name.strip() != "lo" and len(n) >= 12:
            got, sent, bad = got + float(n[0]), sent + float(n[8]), bad + float(n[2]) + float(n[3]) + float(n[10]) + float(n[11])
    return out | {"net-in": got, "net-out": sent, "net-errors": bad}


def linux_levels() -> dict[str, float]:
    mem = {k: float(v.split()[0]) for k, _, v in (line.partition(":") for line in (PROC / "meminfo").read_text().splitlines()) if v.strip()}
    out = {"mem": 100 * (1 - mem.get("MemAvailable", mem.get("MemFree", 0.0)) / mem["MemTotal"]), "load": float((PROC / "loadavg").read_text().split()[0]) / (os.cpu_count() or 1),
           "procs": float(sum(1 for p in PROC.iterdir() if p.name.isdigit()))}
    if mem.get("SwapTotal"):
        out["swap"] = 100 * (1 - mem["SwapFree"] / mem["SwapTotal"])
    return out | {"disk": fullest(p[1].replace("\\040", " ") for p in (line.split() for line in (PROC / "mounts").read_text().splitlines()) if len(p) > 2 and p[2] in _REAL)}


# Windows ----------------------------------------------------------------------------------------------------------------------------------
def windows_counters() -> dict[str, float]:
    import ctypes
    idle, kernel, user = (ctypes.c_ulonglong() for _ in range(3))
    ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user))  # type: ignore[attr-defined]
    return {"cpu.all": float(kernel.value + user.value), "cpu.idle": float(idle.value)}  # the kernel's time holds the idle time


def windows_levels() -> dict[str, float]:
    import ctypes

    class Memory(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong), *[(n, ctypes.c_ulonglong) for n in ("total", "free", "total_page", "free_page", "total_virtual", "free_virtual", "extended")]]
    m = Memory()
    m.length = ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))  # type: ignore[attr-defined]
    return {"mem": 100 * (1 - m.free / m.total), "disk": fullest(f"{c}:\\" for c in "CDEFGHIJKLMNOPQRSTUVWXYZ" if os.path.exists(f"{c}:\\"))}


# both -------------------------------------------------------------------------------------------------------------------------------------
def fullest(places) -> float:
    most = 0.0
    for place in places:
        try:
            size = shutil.disk_usage(place)
        except OSError:
            continue
        if size.total:
            most = max(most, 100 * size.used / (size.used + size.free) if size.used + size.free else 0.0)
    return most


def connects(target: str) -> dict[str, float]:
    """How long a connection to a port takes, such as the database this server needs. Nothing is sent over it."""
    host, _, port = target.rpartition(":")
    began = time.perf_counter()
    try:
        with socket.create_connection((host.strip("[]"), int(port)), timeout=5):
            return {"latency": 1000 * (time.perf_counter() - began), "latency-errors": 0.0}
    except OSError:
        return {"latency-errors": 100.0}


class Collector:
    def __init__(self, target: str = "") -> None:
        windows = sys.platform == "win32"
        self.counters, self.levels, self.target = windows_counters if windows else linux_counters, windows_levels if windows else linux_levels, target
        self.before, self.at = self.counters(), time.monotonic()

    def read(self) -> dict[str, float]:
        new, at = self.counters(), time.monotonic()
        gone, old = max(at - self.at, 1e-6), self.before
        self.before, self.at = new, at
        out, all_time = {}, new["cpu.all"] - old["cpu.all"]
        if all_time > 0:
            out["cpu"] = min(100.0, max(0.0, 100 * (1 - (new["cpu.idle"] - old["cpu.idle"]) / all_time)))
        # A counter that went back was started again; that gives no rate, and no made-up one either.
        out |= {k: (new[k] - old[k]) / gone for k in new if not k.startswith("cpu.") and k in old and new[k] >= old[k]}
        out |= self.levels()
        return out | (connects(self.target) if self.target else {})


def send(url: str, key: str, readings: list[tuple[str, float, float]]) -> dict:
    body = json.dumps({"readings": [{"measure": m, "at": at, "value": round(v, 4)} for m, at, v in readings]}).encode()
    ask = urllib.request.Request(url.rstrip("/") + "/api/collect", data=body, headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}", "User-Agent": "secant-collector"})
    with urllib.request.urlopen(ask, timeout=10) as answer:
        return json.load(answer)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="secant_collector.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--every", type=float, default=10, help="seconds between two readings (5 to 60)")
    ap.add_argument("--connect", default="", metavar="HOST:PORT", help="also measure how long a connection to this port takes")
    ap.add_argument("--show", action="store_true", help="print one set of readings and send nothing")
    ap.add_argument("--times", type=int, default=0, help="stop after so many sets of readings; 0 goes on")
    a = ap.parse_args(argv)
    every = min(60.0, max(5.0, a.every))
    if a.show:
        one = Collector(a.connect)
        time.sleep(1)
        print(json.dumps({k: round(v, 3) for k, v in one.read().items()}, indent=1))
        return 0
    url, key = os.environ.get("SECANT_URL", ""), os.environ.get("SECANT_COLLECTOR_KEY", "")
    where = urlsplit(url)
    if where.scheme not in ("http", "https") or not key:
        print("Set SECANT_URL and SECANT_COLLECTOR_KEY first. The key is shown when a server is added in Secant.", file=sys.stderr)
        return 2
    if where.scheme == "http" and where.hostname not in ("localhost", "127.0.0.1", "::1"):
        print("SECANT_URL has to begin with https:// unless Secant runs on this computer: the key would travel readable for everybody on the way.", file=sys.stderr)
        return 2
    one, waiting, done, said = Collector(a.connect), deque(maxlen=MOST_KEPT), 0, ""
    while True:
        time.sleep(every)
        now = time.time()
        waiting.extend((m, now, v) for m, v in one.read().items())
        try:
            while waiting:
                some = [waiting[i] for i in range(min(AT_ONCE, len(waiting)))]
                answer = send(url, key, some)
                for _ in some:
                    waiting.popleft()
                news = f"Secant did not take {answer['refused']} readings: {answer['why']}" if answer.get("refused") else "Secant takes the readings."
                if news != said:
                    print(news, flush=True)
                    said = news
        except urllib.error.HTTPError as exc:
            if exc.code == 401:
                print("Secant doesn't know this key any more. Make a new one in Secant and start again.", file=sys.stderr)
                return 1
            news = f"Secant answered {exc.code}; trying again."
        except (OSError, ValueError) as exc:
            news = f"Secant can't be reached ({type(exc).__name__}); the readings are kept and sent later."
        if news != said:
            print(news, file=sys.stderr, flush=True)
            said = news
        done += 1
        if a.times and done >= a.times:
            return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
