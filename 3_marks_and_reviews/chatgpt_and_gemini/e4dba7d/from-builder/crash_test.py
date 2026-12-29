import sys, json, tempfile, shutil
sys.path.insert(0, "/home/user/swR2")
from pathlib import Path
from ingest.anything.assemble import read_any
from secant_court import court
p = Path("/tmp/c4/live_retry_storm_from_front_30501")
def nested(n):
    d = {}
    for _ in range(n): d = {"a": d}
    return d
tests = {
  "changes_header_only.csv": "id,time,service,summary\n",
  "changes_empty.json": "",
  "deploys.json": json.dumps({"changes": []}),
  "deep.json": None,
  "wide.csv": None,
}
for name in tests:
    with tempfile.TemporaryDirectory() as tmp:
        b = Path(tmp) / "b"; shutil.copytree(p, b, ignore=shutil.ignore_patterns("expected.json"))
        if name == "deep.json":
            (b / name).write_text('{"a":' * 50000 + "1" + "}" * 50000)
        elif name == "wide.csv":
            cols = [f"c{i}" for i in range(30000)]
            (b / name).write_text(",".join(cols) + "\n" + ",".join("1" for _ in cols) + "\n" + ",".join("2" for _ in cols) + "\n")
        else:
            (b / name).write_text(tests[name])
        import time; t0 = time.time()
        try:
            a = court.investigate(read_any(b, Path(tmp) / "e"))
            print(f"{name:26s} {a['verdict']} {a['root']} {a['band']}  {time.time()-t0:.1f}s")
        except Exception as x:
            print(f"{name:26s} CRASH {type(x).__name__}: {str(x)[:120]}  {time.time()-t0:.1f}s")
