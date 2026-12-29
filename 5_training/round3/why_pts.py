"""Which points overturned Secant's own first service: python why_pts.py <recording folder>"""
import json, os, sys, tempfile
from pathlib import Path
code = str(Path.home() / "work/r6code"); sys.path[:0] = [code, code + "/SECANT_RESEARCH/ingestion"]
import numpy as np, formats
from secant_court import points
from ingest.anything.assemble import read_any
from secant_court import court
keep = {}
real = points.count
def count(times, series, since, spans, lines, nodes):
    keep["x"], keep["nodes"] = real(times, series, since, spans, lines, nodes), nodes; return keep["x"]
points.count = count
for f in map(Path, sys.argv[1:]):
    t = json.loads((f / "truth.json").read_text()); right = (t.get("expect") or {}).get("services") or [t.get("node")]
    with tempfile.TemporaryDirectory() as tmp:
        made = formats.write_all(f, Path(tmp) / "m")["otlp"]; ev = read_any(made, Path(tmp) / "e")
        os.environ["SECANT_POINTS"] = "off"; a = court.investigate(ev)["root"]; os.environ["SECANT_POINTS"] = "on"; b = court.investigate(ev)["root"]
    print("##", f.name, t["kind"], "right", right, "| before", a, "| now", b)
    if a != b and a and b:
        i, j = keep["nodes"].index(b.partition(":")[2]), keep["nodes"].index(a.partition(":")[2])
        d = {k: p * (keep["x"][k][i] - keep["x"][k][j]) for k, p in points.POINTS.items()}; print("   now minus before:", [(k, round(v, 2)) for k, v in sorted(d.items(), key=lambda q: -abs(q[1])) if abs(v) > .15])
