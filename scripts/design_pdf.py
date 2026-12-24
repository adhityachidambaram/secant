"""docs/design_document.md as a PDF, printed by the Edge or Chrome that is installed. The brief allows four pages; more is an error.

python scripts/design_pdf.py"""
from __future__ import annotations

import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / "docs" / "design_document.md"
MOST_PAGES = 4
BROWSERS = ("msedge", "google-chrome", "chromium", "chrome", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
STYLE = """@page { size: A4; margin: 13mm 14mm } body { font: 9.1pt/1.36 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; color: #111; margin: 0 }
h1 { font-size: 17pt; margin: 0 0 1mm } h2 { font-size: 12pt; margin: 4mm 0 1.2mm; border-bottom: 1px solid #111 } p, ul, ol { margin: 0 0 1.8mm } ul, ol { padding-left: 5mm } li { margin: 0 0 .5mm }
table { border-collapse: collapse; width: 100%; margin: 0 0 2.4mm; font-size: 8.3pt; line-height: 1.28 } th, td { text-align: left; vertical-align: top; padding: .7mm 2.4mm .7mm 0; border-bottom: .5px solid #999 }
th { border-bottom: 1px solid #111; font-weight: 600 } tr, svg { break-inside: avoid } h2 { break-after: avoid } code { font: 8.2pt Consolas, Menlo, monospace } a { color: inherit } svg { display: block; width: 100%; margin: 1mm 0 2.4mm }"""


def _picture() -> str:
    """The flow of the design document's diagram, drawn here because a browser alone doesn't know Mermaid."""
    names = [("Platform", "Git, warehouse, runs,", "logs, ledger"), ("ingest", "finds the odd day"), ("evidence folder", "frozen"), ("agent", "order of work,", "collects evidence"),
             ("Court", "test, undo, replay"), ("approval package", "pending_human_", "approval")]
    box = lambda x, y, high, lines, colour="#111", dash="": (
        f'<rect x="{x}" y="{y}" width="98" height="{high}" fill="none" stroke="{colour}" {dash}/>'
        + "".join(f'<text x="{x + 49}" y="{y + 15 + 11 * i}" fill="{colour}" {"font-weight=\"600\"" if not i else ""}>{line}</text>' for i, line in enumerate(lines)))
    arrow = lambda path, colour="#111", dash="", start="": f'<path d="{path}" fill="none" stroke="{colour}" {dash} {start} marker-end="url(#{"b" if colour != "#111" else "a"})"/>'
    parts = [box(1 + 124 * i, 62, 46, lines) for i, lines in enumerate(names)] + [arrow(f"M{99 + 124 * i} 85 h24") for i in range(5)]
    dashed, blue = 'stroke-dasharray="4 3"', "#1b4b9b"
    parts += [box(497, 1, 24, ["model, optional"], dash=dashed), arrow("M546 25 v35", dash=dashed), '<text x="551" y="46" text-anchor="start">suspects only</text>',
              box(621, 140, 24, ["service, console"]), arrow("M670 108 v30"), box(497, 140, 24, ["person"], blue), arrow("M597 152 h22", blue, start='marker-start="url(#b)"'),
              arrow("M497 152 H50 V110", blue), f'<text x="270" y="147" fill="{blue}">carries out the plan, outside Secant</text>']
    head = "".join(f'<marker id="{n}" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 8 4 0 8z" fill="{c}"/></marker>' for n, c in (("a", "#111"), ("b", blue)))
    return f'<svg viewBox="0 0 720 166" font-size="9" text-anchor="middle"><defs>{head}</defs>{"".join(parts)}</svg>'


def _inline(text: str) -> str:
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return re.sub(r"(?<!\*)\*([^*]+)\*", r"<em>\1</em>", re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text))


def page(text: str) -> str:
    """The few forms of Markdown that the design document uses."""
    out = []
    for block in re.split(r"\n{2,}", re.sub(r"<!--.*?-->", "", text)):
        lines = [line for line in block.strip("\n").split("\n") if line.strip()]
        while lines:
            first = lines[0]
            if first.startswith("```mermaid"):
                out.append(_picture())
                lines = []
            elif found := re.match(r"(#+) (.+)", first):
                out.append(f"<h{len(found[1])}>{_inline(found[2])}</h{len(found[1])}>")
                lines = lines[1:]
            elif first.startswith("|"):
                rows = [[_inline(c.strip()) for c in line.strip().strip("|").split("|")] for line in lines if line.startswith("|") and not re.fullmatch(r"\|[-:|\s]+", line)]
                out.append("<table><tr>" + "".join(f"<th>{c}</th>" for c in rows[0]) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows[1:]) + "</table>")
                lines = [line for line in lines if not line.startswith("|")]
            elif re.match(r"- |\d+\. ", first):
                tag = "ul" if first.startswith("- ") else "ol"
                out.append(f"<{tag}>" + "".join(f"<li>{_inline(re.sub(r'^(- |[0-9]+[.] )', '', line))}</li>" for line in lines) + f"</{tag}>")
                lines = []
            else:
                own = next((i for i, line in enumerate(lines) if re.match(r"- |\d+\. |\||#", line)), len(lines))
                out.append(f"<p>{_inline(' '.join(lines[:own]))}</p>")
                lines = lines[own:]
    return f"<!doctype html><html lang=en><meta charset=utf-8><title>Secant: design document</title><style>{STYLE}</style>{''.join(out)}</html>"


def main() -> int:
    browser = next((found for name in BROWSERS if (found := shutil.which(name) or (name if Path(name).is_file() else None))), None)
    if not browser:
        print("no Edge or Chrome found; print docs/design_document.md to PDF by hand", file=sys.stderr)
        return 2
    target = SOURCE.with_suffix(".pdf")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        made, printed = Path(folder) / "page.html", Path(folder) / "page.pdf"
        made.write_text(page(SOURCE.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer", f"--user-data-dir={folder}/profile", f"--print-to-pdf={printed}", made.as_uri()],
                       check=True, capture_output=True, timeout=120)
        pages = len(re.findall(rb"/Type\s*/Page\b", printed.read_bytes()))
        if not 1 <= pages <= MOST_PAGES:
            print(f"{pages} pages, {MOST_PAGES} are allowed; nothing was written", file=sys.stderr)
            return 1
        shutil.copyfile(printed, target)
    print(f"{target.name}: {pages} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
