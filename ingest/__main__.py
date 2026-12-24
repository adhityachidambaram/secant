"""python -m ingest check --project shop/secant.yaml [--day 2026-12-21] [--out outputs/shop]
python -m ingest read --bundle incident.json [--out outputs/read]

check reads a project, says what is unusual on the day, and investigates when something is. Exit code: 0 nothing unusual, 1 an incident was
found and waits for a person, 2 the project could not be read.
read shows how an incident of any format was understood, without investigating it. Exit code: 0 it was understood, 2 it was not."""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from agent.graph import run_secant
from report.html_renderer import render_approval_html
from secant_court.bundle import Bundle
from telemetry.structured_log import configure_logging
from telemetry.trace_writer import write_outputs
from tools.evidence_folder import load_bundle

from .anything import NotAnIncident, read_any
from .export import export, last_day
from .project import ProjectError, load_project
from .scan import Finding, as_records, scan


def check(project_file: str | Path, out: str | Path, day: str | None = None, at: str | None = None) -> tuple[Path, list[Finding], dict | None]:
    """Export the day and look at it. Returns (evidence folder, findings, alert or None); the alert is written into the folder."""
    project = load_project(project_file)
    day = day or last_day(project)
    folder = export(project, Path(out) / f"{project.name}-{day}", day, at)
    with Bundle(folder) as b:
        found, alert = scan(b)
    (folder / "findings.json").write_text(json.dumps(as_records(found), indent=1), encoding="utf-8")
    if alert:
        (folder / "alert.json").write_text(json.dumps(alert, indent=1, default=str), encoding="utf-8")
    return folder, found, alert


def show(bundle: str | Path, out: str | Path) -> None:
    """Print what was recognised in a bundle, what was assumed, and what was left out."""
    folder = read_any(bundle, out)
    alert, note = (json.loads((folder / f"{name}.json").read_text(encoding="utf-8")) for name in ("alert", "source"))
    print(f"[SECANT] alert    {alert['node']} on {alert['day']}, fired {alert['fired_at']}: {alert['summary']}")
    for name in ("jobs", "runs", "changes", "metrics", "ledger", "past_incidents", "sql"):
        print(f"[SECANT] {name:8.8} {len(json.loads((folder / f'{name}.json').read_text(encoding='utf-8')))}")
    print(f"[SECANT] log      {sum(1 for x in (folder / 'logs.jsonl').read_text(encoding='utf-8').splitlines() if x)} lines")
    for title, key in (("assumed", "assumed"), ("missing", "not_available"), ("not used", "not_used")):
        for text in note[key]:
            print(f"[SECANT] {title:8} {text}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m ingest", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["check", "read"])
    ap.add_argument("--project", help="check: secant.yaml, or the folder that holds it")
    ap.add_argument("--bundle", help="read: a file or a folder in any format")
    ap.add_argument("--day", help="YYYY-MM-DD; the newest day when left out")
    ap.add_argument("--at", help="pretend the check runs at this moment")
    ap.add_argument("--out", help="folder for the evidence and the result (check: outputs/checks; read: nothing is kept when left out)")
    ap.add_argument("--level", type=int, choices=(1, 2), help="1 diagnoses only, 2 also prepares a remedy for approval")
    args = ap.parse_args(argv)
    if (needed := {"check": "project", "read": "bundle"}[args.command]) and not getattr(args, needed):
        ap.error(f"{args.command} needs --{needed}")
    configure_logging()
    if args.command == "read":
        try:
            with tempfile.TemporaryDirectory(prefix="secant_read_", ignore_cleanup_errors=True) as tmp:
                show(args.bundle, args.out or tmp)
        except NotAnIncident as exc:
            print(f"[SECANT] stopped: {exc}", file=sys.stderr)
            return 2
        return 0
    try:
        folder, found, alert = check(args.project, args.out or "outputs/checks", args.day, args.at)
        for f in found:
            print(f"  {f.kind:7}{f.where}: {f.why}")
        if alert is None:
            print(f"[SECANT] {folder.name}: nothing unusual")
            return 0
        package, trace, state = run_secant(load_bundle(folder), level=args.level)
    except (ProjectError, ValueError) as exc:
        print(f"[SECANT] stopped: {exc}", file=sys.stderr)
        return 2
    out = write_outputs(folder / "result", package, trace, state.evidence_store, html_content=render_approval_html(package, state.evidence_store))
    d = package.diagnosis
    print(f"[SECANT] {folder.name}: {d.confidence_band.value} {d.root_cause_summary}\n[SECANT] waits for a person: {out}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
