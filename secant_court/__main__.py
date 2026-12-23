"""python -m secant_court run <bundle_dir> | decide <package.json> approve|reject|send_back --name N --reason R --plan H | usage <dir>"""
import argparse
import json
import sys
from pathlib import Path

from . import court, gate, remedy, render


def run(bundle: Path, out: Path) -> dict:
    groups = court.group_alerts(bundle)
    pkg = court.investigate(bundle)
    pkg["alert_groups"] = groups
    pkg["recommendation"] = remedy.recommend(bundle, pkg)
    out.mkdir(parents=True, exist_ok=True)
    name = Path(bundle).name
    (out / f"{name}.package.json").write_text(json.dumps(pkg, indent=1, default=str))
    (out / f"{name}.package.html").write_text(render.page(pkg, name))
    return pkg


def usage(folder: Path) -> dict:
    pk = [json.loads(p.read_text()) for p in Path(folder).glob("*.package.json")]
    tot = dict(incidents=len(pk), model="none in the reference Court (rule floor); the repo declares its model here",
               model_calls=sum(p.get("usage", {}).get("model_calls", 0) for p in pk), tokens=sum(p.get("usage", {}).get("tokens", 0) for p in pk),
               read_queries=sum(p.get("usage", {}).get("read_queries", 0) for p in pk),
               tool_calls=sum(p.get("usage", {}).get("tool_calls", 0) for p in pk),
               within_budget=sum(1 for p in pk if p.get("within_budget", True)), run=court.run_info(), external_services="none",
               seconds_total=round(sum(p.get("seconds", 0) for p in pk), 2))
    (Path(folder) / "usage.json").write_text(json.dumps(tot, indent=1))
    return tot


def main(argv=None):
    ap = argparse.ArgumentParser(prog="secant_court")
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run"); r.add_argument("bundle"); r.add_argument("--out", default="outputs")
    d = sp.add_parser("decide"); d.add_argument("package"); d.add_argument("decision", choices=gate.DECISIONS)
    d.add_argument("--name", required=True); d.add_argument("--reason", required=True); d.add_argument("--plan", required=True)
    u = sp.add_parser("usage"); u.add_argument("folder")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        p = run(Path(a.bundle), Path(a.out))
        print(json.dumps({k: p[k] for k in ("verdict", "root", "band", "confidence", "domain")}, indent=1))
        print("next step: an engineer approves, rejects or sends back; Secant changes nothing")
    elif a.cmd == "decide":
        print(json.dumps(gate.decide(Path(a.package), a.decision, a.name, a.reason, a.plan), indent=1))
    else:
        print(json.dumps(usage(Path(a.folder)), indent=1))


if __name__ == "__main__":
    sys.exit(main())
