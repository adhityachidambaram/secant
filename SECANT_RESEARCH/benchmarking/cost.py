"""Phase 8: what one investigation costs, measured through the whole product, each in a fresh process.

For each recording: the raw bundle (OpenTelemetry spans, Prometheus readings, logs, Alertmanager webhook) is written, then read (read_any) and investigated.
Reported per recording: the bundle's size, seconds to read it, seconds to investigate, and the process's peak memory.

python SECANT_RESEARCH/benchmarking/cost.py --seeds 1-1999 --every 10 --out SECANT_RESEARCH/reports/cost.json"""
from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYSTEMS = ROOT / "reconstructed_incidents/systems"
ONE = r'''
import json, sys, tempfile, time
from pathlib import Path


def peak_mb():
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    except ImportError:
        import ctypes
        from ctypes import wintypes as w
        class Memory(ctypes.Structure):
            _fields_ = [("cb", w.DWORD), ("faults", w.DWORD), ("peak", ctypes.c_size_t), *((f"other{i}", ctypes.c_size_t) for i in range(7))]
        kernel, found = ctypes.WinDLL("kernel32"), Memory(cb=ctypes.sizeof(Memory))
        kernel.GetCurrentProcess.restype = w.HANDLE
        kernel.K32GetProcessMemoryInfo.argtypes = [w.HANDLE, ctypes.POINTER(Memory), w.DWORD]
        if not kernel.K32GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(found), found.cb):
            raise OSError("Windows did not say how much memory was used")
        return found.peak / 1024 ** 2


code, folder = sys.argv[1], Path(sys.argv[2])
sys.path[:0] = [code, code + "/SECANT_RESEARCH/ingestion"]
import formats
from ingest.anything.assemble import read_any
from secant_court import court
with tempfile.TemporaryDirectory() as tmp:
    made = formats.write_all(folder, Path(tmp) / "made")["otlp"]
    size = sum(f.stat().st_size for f in made.rglob("*") if f.is_file())
    t0 = time.perf_counter(); evidence = read_any(made, Path(tmp) / "evidence")
    t1 = time.perf_counter(); answer = court.investigate(evidence)
    t2 = time.perf_counter()
print(json.dumps(dict(bytes=size, read_seconds=round(t1 - t0, 3), investigate_seconds=round(t2 - t1, 3),
                      peak_mb=round(peak_mb(), 1), verdict=answer.get("verdict"))))
'''


def main() -> None:
    ask = argparse.ArgumentParser()
    ask.add_argument("--seeds", required=True)
    ask.add_argument("--every", type=int, default=1, help="take one recording in this many")
    ask.add_argument("--code", default=str(ROOT.parent))
    ask.add_argument("--out", type=Path, required=True)
    a = ask.parse_args()
    low, high = map(int, a.seeds.split("-"))
    folders = [f for f in sorted(SYSTEMS.iterdir()) if (f / "truth.json").exists() and low <= json.loads((f / "truth.json").read_text())["seed"] <= high][::a.every]
    rows = []
    for f in folders:
        done = subprocess.run([sys.executable, "-P", "-c", ONE, a.code, str(f)], capture_output=True, text=True, timeout=300)
        rows.append(dict(case=f.name, **json.loads(done.stdout.strip().splitlines()[-1])) if done.returncode == 0 else dict(case=f.name, failed=done.stderr[-200:]))
    ok = [r for r in rows if "failed" not in r]
    if not ok:
        raise SystemExit(f"no recording could be measured: {rows[0]['failed'] if rows else 'none has such a seed'}")
    q = lambda key, p: round(statistics.quantiles([r[key] for r in ok], n=100)[p - 1], 3) if len(ok) > 1 else None
    result = dict(seeds=a.seeds, every=a.every, recordings=len(rows), failed=len(rows) - len(ok),
                  bundle_kb=dict(median=round(statistics.median(r["bytes"] for r in ok) / 1024, 1), largest=round(max(r["bytes"] for r in ok) / 1024, 1)),
                  read_seconds=dict(median=statistics.median(r["read_seconds"] for r in ok), p95=q("read_seconds", 95), slowest=max(r["read_seconds"] for r in ok)),
                  investigate_seconds=dict(median=statistics.median(r["investigate_seconds"] for r in ok), p95=q("investigate_seconds", 95), slowest=max(r["investigate_seconds"] for r in ok)),
                  peak_mb=dict(median=statistics.median(r["peak_mb"] for r in ok), p95=q("peak_mb", 95), largest=max(r["peak_mb"] for r in ok)))
    a.out.write_text(json.dumps(dict(result=result, rows=rows), indent=1), encoding="utf-8")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
