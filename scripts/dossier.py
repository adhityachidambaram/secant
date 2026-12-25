"""Make the technical dossier, docs/secant_dossier.html and .pdf. Its text is scripts/dossier_page.html; every result in it is read from docs/results/.

python scripts/dossier.py            # both files
python scripts/dossier.py --no-pdf   # only the page

The worked example is a run of the demo company. Its numbers are kept in docs/results/example.json; delete that file to make them anew."""
from __future__ import annotations

import base64
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from jinja2 import Environment, StrictUndefined  # noqa: E402

from bench.publish import ADDED, TABLES, named, public, second_look  # noqa: E402
from harness.budgets import load_budgets  # noqa: E402
from ingest import warehouse  # noqa: E402
from scripts.design_pdf import BROWSERS  # noqa: E402
from secant_court import context, decide, next_step, repair, tolerance, trend, trial  # noqa: E402

RESULTS, DOCS = ROOT / "docs" / "results", ROOT / "docs"
FOLDERS = ("secant_court", "agent", "ingest", "service", "frontend", "tools", "harness", "claims", "guardrails", "dual_llm", "schemas", "report", "telemetry", "demo", "bench", "tests", "scripts")


class Sketch:
    """Boxes and arrows. kind: "" ink, "blue" what a person does, "red" what is wrong, "maybe" optional, "quiet" background."""

    def __init__(self, width: int, height: int, label: str) -> None:
        self.size, self.label, self.parts = (width, height), label, []

    def box(self, x: int, y: int, w: int, h: int, title: str, *lines: str, kind: str = "") -> None:
        top = y + h / 2 - 8 * len(lines) + 5
        self.parts.append(f'<rect class="{kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="4"/><text class="name {kind}" x="{x + w / 2}" y="{top}">{html.escape(title)}</text>'
                          + "".join(f'<text class="{kind}" x="{x + w / 2}" y="{top + 17 * (i + 1)}">{html.escape(line)}</text>' for i, line in enumerate(lines)))

    def area(self, x: int, y: int, w: int, h: int, title: str) -> None:
        self.parts.append(f'<rect class="area" x="{x}" y="{y}" width="{w}" height="{h}" rx="4"/><text class="start" x="{x + 12}" y="{y + 20}">{html.escape(title)}</text>')

    def arrow(self, *points: tuple[int, int], kind: str = "", both: bool = False) -> None:
        path, name = "M" + " L".join(f"{x} {y}" for x, y in points), kind or "ink"
        self.parts.append(f'<path class="{kind}" d="{path}" marker-end="url(#{name})"{f" marker-start=\"url(#{name})\"" if both else ""}/>')

    def note(self, x: int, y: int, text: str, kind: str = "", start: bool = False) -> None:
        self.parts.append(f'<text class="note {kind}{" start" if start else ""}" x="{x}" y="{y}">{html.escape(text)}</text>')

    def __str__(self) -> str:
        w, h = self.size
        return f'<div class="wide"><svg class="sketch" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(self.label)}" style="min-width:{min(w, 720)}px">{"".join(self.parts)}</svg></div>'


def before() -> Sketch:
    s = Sketch(920, 170, "The first version: a bundle on disk goes through two engines that are merged; a third engine is never called")
    s.box(10, 60, 130, 50, "Bundle", "on disk")
    s.box(200, 10, 170, 50, "Team pipeline", "rules and playbooks")
    s.box(200, 110, 170, 50, "Court", "one file, 1,384 lines")
    s.box(430, 60, 110, 50, "Merge")
    s.box(600, 60, 130, 50, "Package")
    s.box(790, 60, 120, 50, "Static page", "typed name")
    s.box(430, 125, 110, 36, "p2, unused", kind="maybe")
    for a, b in (((140, 78), (200, 40)), ((140, 92), (200, 130)), ((370, 40), (430, 76)), ((370, 130), (430, 96)), ((540, 85), (600, 85)), ((730, 85), (790, 85))):
        s.arrow(a, b)
    return s


def now() -> Sketch:
    s = Sketch(920, 520, "Now: the platform is only read; evidence is frozen; agent and Court work on it; the package goes to the service; a person decides and carries out the plan outside Secant")
    s.area(40, 8, 870, 92, "The company's platform. Secant only reads it")
    for i, (name, line) in enumerate((("Git", "every change"), ("Warehouse", "DuckDB tables"), ("Run list, logs", "what ran, what failed"), ("Ledger", "independent number"), ("Telemetry", "optional"))):
        s.box(54 + 172 * i, 38, 154, 48, name, line)
    s.box(54, 160, 180, 74, "ingest", "finds the odd day,", "copies what a replay needs")
    s.box(290, 160, 170, 74, "Evidence folder", "frozen, one per day,", "secrets masked")
    s.box(516, 160, 170, 74, "agent", "playbook, read-only tools,", "budget, trace, package")
    s.box(742, 160, 168, 74, "Approval package", "JSON and one page,", "waits for a person")
    s.box(516, 300, 170, 74, "The Court", "suspects, tests, replay,", "verdict, sentences")
    s.box(290, 300, 170, 74, "Language model", "optional, may name", "suspects, never decides", kind="maybe")
    s.box(742, 300, 168, 74, "service", "accounts, runs, reviews,", "audit, search")
    s.box(742, 440, 168, 60, "SQLite", "14 tables")
    s.box(516, 440, 170, 60, "Console", "in the browser")
    s.box(290, 440, 170, 60, "Person", "reads, decides, repairs", kind="blue")
    s.arrow((144, 100), (144, 160))
    s.note(154, 134, "read", start=True)
    for a, b in (((234, 197), (290, 197)), ((460, 197), (516, 197)), ((686, 197), (742, 197)), ((826, 234), (826, 300))):
        s.arrow(a, b)
    s.arrow((601, 234), (601, 300), both=True)
    s.arrow((460, 337), (516, 337), kind="maybe")
    s.arrow((826, 374), (826, 440), both=True)
    s.arrow((742, 350), (714, 350), (714, 470), (686, 470), both=True)
    s.arrow((516, 470), (460, 470), kind="blue", both=True)
    s.arrow((290, 470), (20, 470), (20, 54), (40, 54), kind="blue")
    s.note(34, 460, "carries out the plan, outside Secant", kind="blue", start=True)
    return s


def trust() -> Sketch:
    s = Sketch(920, 330, "Text from the platform is masked and scanned, then kept as data; the reading model has no tools, the planning model sees no text, and only the Court decides")
    s.box(10, 30, 160, 84, "Untrusted text", "logs, commits,", "tickets, table rows", kind="red")
    s.box(220, 30, 150, 84, "Mask", "secrets and names", "become placeholders")
    s.box(420, 30, 160, 84, "Look for orders", "planted instructions", "are withheld and listed")
    s.box(630, 30, 280, 84, "Evidence, kept as data", "each record has an id and a hash", "and says where it came from")
    s.box(420, 210, 160, 84, "Reading model", "no tools, fills", "a fixed form", kind="maybe")
    s.box(10, 210, 160, 84, "Planning model", "sees tool names and", "yes or no, no text", kind="maybe")
    s.box(220, 210, 150, 84, "Read-only tools", "get, list, fetch,", "read, search")
    s.box(630, 210, 280, 84, "The Court", "tests every suggestion again;", "the only part that names a cause")
    for a, b in (((170, 72), (220, 72)), ((370, 72), (420, 72)), ((580, 72), (630, 72)), ((770, 114), (770, 210))):
        s.arrow(a, b)
    s.arrow((500, 114), (500, 210), kind="maybe")
    s.arrow((580, 252), (630, 252), kind="maybe")
    s.arrow((170, 252), (220, 252), kind="maybe")
    s.arrow((295, 210), (295, 160), (690, 160), (690, 114))
    s.note(304, 152, "what the tools fetch", start=True)
    s.note(90, 316, "orders the calls")
    s.note(500, 316, "codes only, no prose")
    return s


def tables() -> Sketch:
    s = Sketch(920, 330, "How the tables hang together: projects have runs and incidents, incidents have versions of a package, a package version gets one decision")
    s.box(10, 20, 140, 50, "users", "one of four roles")
    s.box(10, 130, 140, 50, "sessions", "hash of the token")
    s.box(200, 20, 140, 50, "projects", "a secant.yaml")
    s.box(390, 20, 140, 50, "runs", "check or verify")
    s.box(580, 20, 140, 50, "events", "each step of a run")
    s.box(770, 20, 140, 50, "verifications", "after the fix")
    s.box(200, 130, 140, 50, "incidents", "one bad day")
    s.box(390, 130, 140, 50, "packages", "never changed")
    s.box(580, 130, 140, 50, "decisions", "never changed", kind="blue")
    s.box(390, 250, 140, 50, "reviews", "one-time ticket", kind="blue")
    s.box(580, 250, 140, 50, "opened", "evidence they read", kind="blue")
    s.box(770, 130, 140, 50, "audit", "sealed lines")
    s.box(770, 250, 140, 50, "knowledge", "full-text search")
    s.box(10, 250, 140, 50, "login_failures", "slows guessing")
    for a, b in (((80, 70), (80, 130)), ((340, 45), (390, 45)), ((530, 45), (580, 45)), ((270, 70), (270, 130)), ((340, 155), (390, 155)), ((530, 155), (580, 155)), ((460, 180), (460, 250)), ((530, 275), (580, 275))):
        s.arrow(a, b)
    s.arrow((460, 20), (460, 8), (840, 8), (840, 20))
    s.arrow((150, 60), (175, 60), (175, 225), (430, 225), (430, 250), kind="blue")
    return s


def states() -> Sketch:
    s = Sketch(920, 190, "An incident waits for a decision; it is approved, rejected or sent back; after the repair the check says fixed or not fixed")
    s.box(10, 60, 170, 56, "Waiting", "for a person")
    s.box(290, 10, 170, 50, "Rejected", "with a reason", kind="blue")
    s.box(290, 72, 170, 50, "Approved", "for one exact version", kind="blue")
    s.box(290, 134, 170, 50, "Sent back", "asks for more", kind="blue")
    s.box(570, 72, 150, 50, "Repaired", "by the person", kind="blue")
    s.box(780, 32, 130, 50, "Fixed", "every check passed")
    s.box(780, 112, 130, 50, "Not fixed", "says which failed", kind="red")
    for b in ((290, 35), (290, 97), (290, 159)):
        s.arrow((180, 88), (240, 88), (240, b[1]), b, kind="blue")
    s.arrow((460, 97), (570, 97), kind="blue")
    s.note(515, 88, "outside", kind="blue")
    s.arrow((720, 97), (750, 97), (750, 57), (780, 57))
    s.arrow((720, 97), (750, 97), (750, 137), (780, 137))
    s.arrow((290, 172), (95, 172), (95, 116))
    s.note(190, 188, "a new check, a new version")
    return s


def deployment() -> Sketch:
    s = Sketch(920, 150, "Browser, your reverse proxy, one container with a read-only root; the project is mounted read-only and only the data folder is written")
    s.box(10, 50, 130, 56, "Browser", kind="blue")
    s.box(220, 50, 160, 56, "Reverse proxy", "yours, HTTPS")
    s.box(460, 50, 200, 56, "secant container", "read-only root, user 10001")
    s.box(740, 8, 170, 56, "/project", "mounted read-only")
    s.box(740, 86, 170, 56, "/data", "database, key, evidence")
    s.arrow((140, 78), (220, 78))
    s.arrow((380, 78), (460, 78))
    s.arrow((740, 36), (700, 36), (700, 68), (660, 68))
    s.arrow((660, 90), (700, 90), (700, 114), (740, 114), both=True)
    return s


def example() -> dict:
    """Two edits on one evening in the demo company: one loses revenue, one is a price rise finance agreed to."""
    kept = RESULTS / "example.json"
    if not kept.exists():
        from agent.graph import run_secant
        from demo.shop import Shop
        from ingest.__main__ import check
        from tools.evidence_folder import load_bundle
        with tempfile.TemporaryDirectory(prefix="dossier_", ignore_cleanup_errors=True) as tmp:
            shop = Shop(Path(tmp) / "parcel-shop")
            shop.create(7)
            shop.spoil("peak_and_discount")
            shop.night()
            c = run_secant(load_bundle(check(shop.folder, Path(tmp) / "evidence")[0]))[0].court
        kept.write_text(json.dumps(dict(made_with="demo company, seed 7, case peak_and_discount", engine=c["run"]["code_config_sha256"], verdict=c["verdict"], root=c["root"], band=c["band"],
                                        confidence=c["confidence"], chance=c["calibrated_p"], ledger=c["reference"]["value"], reported=c["attribution"]["baseline"], repair=c["repair"], usage=c["usage"],
                                        claims=[x["text"] for x in c["claims"]], suspects=c["suspects"]), indent=1), encoding="utf-8", newline="\n")
    return json.loads(kept.read_text(encoding="utf-8"))


def ruler(found: dict) -> str:
    """What the report says with one thing taken out at a time, against the ledger."""
    said = {k: v["summary"] for k, v in found["suspects"].items()}
    rows = [("As reported", "", found["reported"], "wrong")]
    for way in sorted(found["repair"]["alone"], key=lambda w: abs(w["total"] - found["ledger"])):
        change = next((s for s in way["suspects"] if s.startswith("change:") and way["undo"] == s), None)
        name = f"Without commit {change.split(':')[1]}" if change else f"{way['undo']} as on healthy days"
        rows.append((name, said.get(change, "an estimate"), way["total"], "cause" if way["undo"] in found["repair"]["members"] else ""))
    low, high = min(r[2] for r in rows), max([r[2] for r in rows] + [found["ledger"]])
    at = lambda v: 372 + 380 * (v - low) / ((high - low) or 1)
    high_px, parts = 46 + 58 * len(rows), []
    truth = at(found["ledger"])
    for i, (name, what, total, kind) in enumerate(rows):
        y = 74 + 58 * i
        if i % 2 == 0:
            parts.append(f'<rect class="stripe" x="0" y="{y - 29}" width="920" height="58"/>')
        parts.append(f'<text class="start {"name" if kind else ""}" x="12" y="{y + (5 if not what else -3)}">{html.escape(name)}</text>' + (f'<text class="start note" x="12" y="{y + 15}">{html.escape(what[:46] + ("…" if len(what) > 46 else ""))}</text>' if what else ""))
        if i:
            parts.append(f'<line class="{kind or "way"}" x1="{at(found["reported"])}" x2="{at(total)}" y1="{y}" y2="{y}"/>')
        parts.append(f'<circle class="{kind or "way"}" cx="{at(total)}" cy="{y}" r="6"/>')
        parts.append(f'<text class="end {"name" if kind else ""} {"red" if kind == "wrong" else ""}" x="908" y="{y + 5}">{total:,.2f}</text>')
        if kind == "cause":
            parts.append(f'<line class="total" x1="842" x2="908" y1="{y + 11}" y2="{y + 11}"/><line class="total" x1="842" x2="908" y1="{y + 14}" y2="{y + 14}"/>')
    parts += [f'<line class="truth" x1="{truth}" x2="{truth}" y1="36" y2="{high_px}"/>', f'<text class="name" x="{truth}" y="26">Ledger {found["ledger"]:,.2f}</text>', '<text class="end note" x="908" y="26">the report says</text>']
    return f'<div class="wide"><svg class="ruler" viewBox="0 0 920 {high_px + 4}" role="img" aria-label="What the report says with one thing taken out at a time" style="min-width:720px">{"".join(parts)}</svg></div>'


def bars(rows: list[tuple[str, int, int, int]], red: bool = False) -> str:
    """Pairs of bars: first version above, now below. rows: name, out of, first, now."""
    parts, high = [], 46 * len(rows) + 8
    for i, (name, n, first, second) in enumerate(rows):
        y = 6 + 46 * i
        parts.append(f'<text class="start" x="0" y="{y + 21}">{html.escape(name)}</text>')
        for k, (value, kind) in enumerate(((first, "first"), (second, "wrong" if red else "second"))):
            length = 480 * value / n
            parts.append((f'<rect class="{kind}" x="260" y="{y + 16 * k}" width="{max(length, 1.5):.1f}" height="13" rx="2"/>' if value else "") + f'<text class="start figure" x="{268 + length:.1f}" y="{y + 11 + 16 * k}">{value} of {n}</text>')
    return f'<div class="wide"><svg class="bars" viewBox="0 0 860 {high}" role="img" aria-label="First version and now, side by side" style="min-width:640px">{"".join(parts)}</svg></div>'


def read(name: str) -> dict | None:
    file = RESULTS / f"{name}.json"
    return json.loads(file.read_text(encoding="utf-8")) if file.exists() else None


def table(name: str) -> str:
    """One of the tables of docs/benchmarks.md, as HTML."""
    rows = [[re.sub(r"`([^`]*)`", r"<code>\1</code>", html.escape(c.strip())) for c in line.strip("|").split("|")] for line in TABLES[name]().splitlines() if line.startswith("|") and set(line) - set("|-: ")]
    line = lambda cells: f"<tr><th>{cells[0]}</th>" + "".join(f'<td class="figure">{c}</td>' for c in cells[1:]) + "</tr>"
    if not rows:
        return f"<p>{re.sub(r'`([^`]*)`', r'<code>\1</code>', html.escape(TABLES[name]()))}</p>"
    return f"<table><thead><tr>{''.join(f'<th>{c}</th>' for c in rows[0])}</tr></thead><tbody>{''.join(map(line, rows[1:]))}</tbody></table>"


def groups() -> list[dict]:
    old, new, bare = (read(n)["summary"] for n in ("before", "now", "now_without_ledger"))
    return [dict(name=g.replace("_", " "), n=s["n"], first=old[g]["right"], now=s["right"], settled=s["settled_right"] + s["settled_wrong"], wrong=s["settled_wrong"], bare=bare[g]["right"], added=g in ADDED)
            for g, s in new.items() if g != "all"]


def size() -> list[dict]:
    out = []
    for folder in FOLDERS:
        files = [p for p in (ROOT / folder).rglob("*") if p.suffix in (".py", ".ts", ".tsx", ".css", ".html", ".sql") and not {"__pycache__", "node_modules", "dist"} & set(p.parts)]
        out.append(dict(folder=folder, files=len(files), lines=sum(len(p.read_text(encoding="utf-8").splitlines()) for p in files)))
    return out


def page() -> str:
    env = Environment(autoescape=False, undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
    env.filters |= dict(money=lambda v: f"{v:,.2f}", pct=lambda v: f"{100 * v:.0f}%")
    case, results = example(), {n: read(n) for n in ("before", "now", "before_without_ledger", "now_without_ledger", "comparison", "switched_off", "belief", "detection", "models", "scale", "tests")}
    first, new = results["before"]["summary"]["all"], results["now"]["summary"]["all"]
    n, by_group = new["n"], groups()
    outside, blind = ([r for d in public(ending).values() for r in d["rows"]] for ending in ("", "_first_look"))
    again = second_look()
    picture = base64.b64encode((DOCS / "assets" / "incident.png").read_bytes()).decode()
    return env.from_string((ROOT / "scripts" / "dossier_page.html").read_text(encoding="utf-8")).render(
        outside=dict(n=len(outside), first=named(outside, "secant"), blind_n=len(blind), blind=named(blind, "secant"), again_n=len(again), again=named(again, "secant")),
        **results, first=first, new=new, bare=results["now_without_ledger"]["summary"]["all"], bare_first=results["before_without_ledger"]["summary"]["all"], n=n,
        case=case, picture=picture, size=size(), version=results["now"]["engine"], budgets=load_budgets(), context=context, decide=decide, next_step=next_step, repair=repair, tolerance=tolerance,
        trend=trend, trial=trial, warehouse=warehouse, tables={name: table(name) for name in TABLES if name != "engine" and (name != "scale" or results["scale"])},
        figures=dict(ruler=ruler(case), before=before(), now=now(), trust=trust(), tables=tables(), states=states(), deployment=deployment(),
                     headline=bars([("Named the cause", n, first["right"], new["right"]), ("Settled, and right", n, first["settled_right"], new["settled_right"])]),
                     mistakes=bars([("Settled, and wrong", n, first["settled_wrong"], new["settled_wrong"]), ("Blamed an innocent change", n, first["innocent_blamed"], new["innocent_blamed"]),
                                    ("Cleared the true cause", n, first["fault_cleared"], new["fault_cleared"])], red=True),
                     groups=bars([(g["name"], g["n"], g["first"], g["now"]) for g in by_group])))


def main() -> int:
    made = DOCS / "secant_dossier.html"
    made.write_text(page(), encoding="utf-8", newline="\n")
    print(made)
    if "--no-pdf" in sys.argv:
        return 0
    browser = next((found for name in BROWSERS if (found := shutil.which(name) or (name if Path(name).is_file() else None))), None)
    if not browser:
        print("No Edge, Chrome or Chromium found: open the page and print it.")
        return 1
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        printed = Path(folder) / "dossier.pdf"
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer", "--generate-pdf-document-outline", f"--user-data-dir={folder}/profile", f"--print-to-pdf={printed}", made.as_uri()],
                       check=True, capture_output=True, timeout=120)
        shutil.copyfile(printed, DOCS / "secant_dossier.pdf")
    print(DOCS / "secant_dossier.pdf")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
