"""When should a service incident name a cause at all? Rules compared on learning recordings only (rows from healthy_features.py).

A rule that names nothing on a healthy system and still names the faulty service on a faulty one wins. Faults it stops naming count against it.

python SECANT_RESEARCH/benchmarking/name_or_not.py rows/product_learn.json"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def lead(r: dict) -> dict:
    return r["ranked"][0] if r["ranked"] else dict(belief=None, rise=0.0, out=[], sure=False)


RULES = {
    "as shipped: any suspect": lambda r: r["verdict"] == "LIKELY_CAUSE",
    "the learned signs speak": lambda r: (lead(r)["belief"] or 0) > 0.5,
    "a measure at least doubled": lambda r: lead(r)["rise"] >= 0.69,
    "signs speak or a measure doubled": lambda r: (lead(r)["belief"] or 0) > 0.5 or lead(r)["rise"] >= 0.69,
    "signs speak or a measure rose half": lambda r: (lead(r)["belief"] or 0) > 0.5 or lead(r)["rise"] >= 0.41,
    "signs speak or two measures out": lambda r: (lead(r)["belief"] or 0) > 0.5 or len(lead(r)["out"]) >= 2,
}


def main() -> None:
    rows = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    assert all(r["seed"] < 2000 for r in rows), "only learning recordings"
    healthy, faults = [r for r in rows if not r["right"]], [r for r in rows if r["right"]]
    out = {}
    for name, named in RULES.items():
        out[name] = dict(healthy_named=f"{sum(map(named, healthy))} of {len(healthy)}",
                         faults_named_right=f"{sum(named(r) and r['root'] in r['right'] for r in faults)} of {len(faults)}",
                         faults_named_wrong=sum(named(r) and r["root"] not in r["right"] for r in faults),
                         faults_not_named=sum(not named(r) for r in faults))
        print(f"{name:38}", out[name])
    missed = [(r["kind"], r["case"]) for r in faults if not RULES["signs speak or a measure doubled"](r)]
    print("not named by 'signs speak or a measure doubled':", sorted(missed)[:30])
    Path(sys.argv[1]).with_name("name_or_not.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
