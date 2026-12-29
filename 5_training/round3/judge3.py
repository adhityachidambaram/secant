"""The verdict by SPLIT3.md. python judge3.py [on|net]"""
import json, sys
from pathlib import Path
from final import exact
R = Path.home() / "data/final3/results"; new = sys.argv[1] if len(sys.argv) > 1 else "on"
load = lambda w, v: {c["case"]: c for c in json.loads((R / f"{w}_{v}.json").read_text())["cases"]}
T = [0] * 9
for label, parts in (("Internet provider (A)", ("A1", "A2")), ("Bank (B)", ("B",)), ("IBM's shop", ("IT",))):
    a, b = {}, {}
    for w in parts: a |= load(w, "off"); b |= load(w, new)
    o, q = [c for c in a if not a[c]["healthy"]], [c for c in a if a[c]["healthy"]]
    r = [len(o), sum(a[c]["right"] for c in o), sum(b[c]["right"] for c in o), sum(b[c]["right"] and not a[c]["right"] for c in o), sum(a[c]["right"] and not b[c]["right"] for c in o),
         sum(a[c]["sure_wrong"] for c in o), sum(b[c]["sure_wrong"] for c in o), sum(a[c]["named"] for c in q), sum(b[c]["named"] for c in q)]
    T = [x + y for x, y in zip(T, r)]
    print(f"{label:22} outages {r[0]}: right {r[1]} -> {r[2]} (won {r[3]}, lost {r[4]}, p {exact(r[3], r[4]):.4f}); named {sum(a[c]['named'] for c in o)} -> {sum(b[c]['named'] for c in o)}; sure and wrong {r[5]} -> {r[6]}; quiet accused {r[7]} -> {r[8]} of {len(q)}")
print(f"{'Together':22} outages {T[0]}: right {T[1]} -> {T[2]} (won {T[3]}, lost {T[4]}, p {exact(T[3], T[4]):.4f}); sure and wrong {T[5]} -> {T[6]}; quiet accused {T[7]} -> {T[8]}")
