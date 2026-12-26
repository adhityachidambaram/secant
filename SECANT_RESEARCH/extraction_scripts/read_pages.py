"""Readable text of every page that was fetched, and the sentences in it that speak about cause, start, impact and repair.

Nothing here decides what caused an incident. It only shortens what a reader has to read."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sources/postmortems/text"
CAUSE = re.compile(r"root cause|caused by|was caused|cause of|because|due to|led to|resulted in|triggered|as a result|bug|misconfig|incorrect|exhaust|expired|deploy|migration|config", re.I)
STRONG = re.compile(r"root cause|caused by|was caused|the cause|triggered by|trigger", re.I)


def text_of(html: str) -> tuple[str, str]:
    soup = BeautifulSoup(html, "lxml")
    title = (soup.title.get_text(" ", strip=True) if soup.title else "")[:200]
    for t in soup(["script", "style", "nav", "header", "footer", "noscript", "svg", "form", "aside"]):
        t.decompose()
    body = max(soup.find_all(["article", "main"]) or [soup.body or soup], key=lambda t: len(t.get_text()))
    lines = [re.sub(r"\s+", " ", x).strip() for x in body.get_text("\n").splitlines()]
    return title, re.sub(r"\s+", " ", " ".join(x for x in lines if x))


def published(html: str) -> str | None:
    for p in (r'"datePublished"\s*:\s*"(\d{4}-\d\d-\d\d)', r'article:published_time"\s+content="(\d{4}-\d\d-\d\d)', r'content="(\d{4}-\d\d-\d\d)[^"]*"\s+property="article:published_time', r'<time[^>]+datetime="(\d{4}-\d\d-\d\d)'):
        if m := re.search(p, html):
            return m[1]
    return None


def key_sentences(text: str, room: int) -> str:
    parts = [s for s in re.split(r"(?<=[.!?])\s+", text) if 40 < len(s) < 420]
    marks = sorted(((3 * bool(STRONG.search(s)) + len(CAUSE.findall(s)), -i) for i, s in enumerate(parts)), reverse=True)
    chosen, used = {0} if parts else set(), 0
    for score, i in marks:
        if not score or used > room:
            break
        chosen.add(-i)
        used += len(parts[-i])
    return " | ".join(parts[i] for i in sorted(chosen))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for link in json.loads((ROOT / "metadata/postmortem_links.json").read_text(encoding="utf-8")):
        if link["status"] != "acquired":
            continue
        html = (ROOT / link["file"]).read_text(encoding="utf-8", errors="ignore")
        title, text = text_of(html)
        (OUT / (Path(link["file"]).stem + ".txt")).write_text(text, encoding="utf-8")
        rows.append(link | dict(title=title, published=published(html), characters=len(text), usable=len(text) > 1200 and bool(CAUSE.search(text))))
    (ROOT / "metadata/pages_read.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")
    print(len(rows), "pages,", sum(r["usable"] for r in rows), "with enough text")


if __name__ == "__main__":
    sys.exit(main())
