import sys, json, tempfile, shutil, csv
sys.path.insert(0, "/home/user/swR2")
from pathlib import Path
from ingest.anything.assemble import read_any
from secant_court import court
cases = sys.argv[1:]
for c in cases:
    p = Path("/tmp/c4") / c
    e = json.load(open(p / "expected.json"))["expect"]
    for tag in ("none", "unrelated", "same_wide"):
        with tempfile.TemporaryDirectory() as tmp:
            b = Path(tmp) / "b"; shutil.copytree(p, b, ignore=shutil.ignore_patterns("expected.json"))
            if tag == "unrelated":
                with open(b / "host_stats.csv", "w", newline="") as f:
                    w = csv.writer(f); w.writerow(["timestamp", "host", "cpu_pct", "disk_free_gb"])
                    for i in range(60): w.writerow([f"2026-12-27T21:{i:02d}:00Z", "build-agent-3", 20 + i % 7, 80 - i * 0.1])
            if tag == "same_wide":
                with open(b / "extra.csv", "w", newline="") as f:
                    w = csv.writer(f); w.writerow(["time", "checkout_latency_ms", "search_latency_ms"])
                    for i in range(60): w.writerow([1798407000 + i * 30, 40 + i % 5, 30 + i % 3])
            try:
                a = court.investigate(read_any(b, Path(tmp) / "e"))
                print(f"{c[:40]:40s} {tag:10s} {a['verdict']:22s} {a['root']} {a['band']}  want {e.get('services')}")
            except Exception as x:
                print(f"{c[:40]:40s} {tag:10s} CRASH {type(x).__name__}: {str(x)[:100]}")
