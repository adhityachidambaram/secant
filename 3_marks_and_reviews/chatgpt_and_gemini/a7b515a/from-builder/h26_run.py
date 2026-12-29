"""Run one version on make_h26 cases: verdict, band, named, others, and whether both faults are named."""
import json, sys, collections
from pathlib import Path
code, cases = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(code))
from secant_court.court import investigate
tally = collections.Counter()
for c in sorted(p for p in cases.iterdir() if p.is_dir()):
    e = json.loads((c / "expected.json").read_text())
    try:
        p = investigate(c)
    except Exception as ex:
        tally[(e["variant"], "CRASH")] += 1; print(c.name, "CRASH", ex); continue
    root, others = p.get("root"), [*(p.get("others_plausible") or []), *(p.get("others_confirmed") or [])]
    names = [n for n in [root, *others] if n]
    if e["false_alarm"]:
        res = "right" if p.get("verdict") in ("FALSE_ALARM", "INSUFFICIENT_EVIDENCE") or not root else ("wrong-sure" if p.get("band") in ("HIGH", "MEDIUM") else "wrong-unsure")
    else:
        hit = [any(n in grp for n in names) for grp in e["both"]]
        res = "both" if all(hit) else ("one" if any(hit) else ("called-fine" if p.get("verdict") == "FALSE_ALARM" else "none"))
        if root and not any(root in grp for grp in e["both"]) and p.get("band") in ("HIGH", "MEDIUM"):
            res += "+wrong-sure"
    tally[(e["variant"], res)] += 1
    print(c.name[-40:], p.get("verdict"), p.get("band"), root, others, p.get("outcome"), "->", res)
for k, v in sorted(tally.items()): print(k, v)
