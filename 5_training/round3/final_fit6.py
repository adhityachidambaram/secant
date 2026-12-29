"""The repaired points: small swings no longer count as a lead, a reading that stopped says nothing by itself, and the learned signs count more where the lines tell of new trouble. Writes them for the engine, and with one system left out."""
import json, exper6 as X
from pathlib import Path
from gate5 import NAMES, table
if __name__ == "__main__":
    X.ROWS = table(); out = Path.home() / "data/r3/points6"; out.mkdir(exist_ok=True); how = "nostop lines"
    for s in ("Hot", "Pet", "Soc", "Tea", "TkD", "old"):
        r, w = X.job((s, how)); d = {k: round(float(v), 3) for k, v in zip(NAMES, w[2:])}; d.pop("its readings stopped"); print(s, r)
        (out / ("all.json" if s == "old" else f"without_{s}.json")).write_text(json.dumps({"belief": round(float(w[0]), 3), "belief with news in the lines": round(float(w[1]), 3), "points": {k: v for k, v in d.items() if v >= .02}}, indent=1))
    print((out / "all.json").read_text())
