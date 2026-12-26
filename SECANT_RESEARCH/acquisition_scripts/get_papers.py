"""Fetches the public record (title, authors, year, abstract, links) of every paper listed in metadata/picked_papers.txt.

arXiv answers for preprints, Crossref and OpenAlex for the rest. Nothing is guessed: a field the service does not give stays empty.

python SECANT_RESEARCH/acquisition_scripts/get_papers.py"""
from __future__ import annotations

import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
AGENT = {"User-Agent": "secant-research/1.0"}
flat = lambda text: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()


def ask(client: httpx.Client, url: str, **params) -> httpx.Response | None:
    for wait in (0, 2, 5):
        time.sleep(wait)
        try:
            answer = client.get(url, params=params)
        except httpx.HTTPError:
            continue
        if answer.status_code in (200, 404):
            return answer if answer.status_code == 200 else None
    return None


def from_arxiv(client: httpx.Client, key: str) -> dict | None:
    answer = ask(client, f"https://arxiv.org/abs/{key}")
    if not answer:
        return None
    page = BeautifulSoup(answer.text, "lxml")
    meta = lambda name: [flat(m["content"]) for m in page.find_all("meta", attrs={"name": f"citation_{name}"})]
    cell = lambda name: flat(found.get_text(" ")) if (found := page.find("td", class_=name)) else ""
    return dict(title=meta("title")[0], authors=[" ".join(reversed(a.split(", ", 1))) for a in meta("author")], year=int(meta("date")[0][:4]), doi=(meta("doi") or [f"10.48550/arXiv.{key}"])[0], venue=cell("jref"), comment=cell("comments"),
                abstract=(meta("abstract") or [""])[0], url=f"https://arxiv.org/abs/{key}", record_from="arXiv")


def from_doi(client: httpx.Client, doi: str) -> dict | None:
    answer = ask(client, f"https://api.crossref.org/works/{doi}")
    if not answer:
        return None
    m = answer.json()["message"]
    more = ask(client, f"https://api.openalex.org/works/doi:{doi}", select="abstract_inverted_index,open_access")
    places = sorted((p, w) for w, at in ((more.json().get("abstract_inverted_index") or {}) if more else {}).items() for p in at)
    return dict(title=flat((m.get("title") or [""])[0]), authors=[flat(f"{a.get('given', '')} {a.get('family', '')}") for a in m.get("author", [])], year=(m.get("issued", {}).get("date-parts") or [[None]])[0][0], doi=doi, venue=flat((m.get("container-title") or [""])[0]), comment="",
                abstract=flat(m.get("abstract")) or " ".join(w for _, w in places), url=f"https://doi.org/{doi}", record_from="Crossref and OpenAlex")


def main() -> None:
    picked = [line.split("|") for line in (ROOT / "metadata/picked_papers.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
    with httpx.Client(headers=AGENT, timeout=15, follow_redirects=True) as client, ThreadPoolExecutor(4) as pool:
        records = pool.map(lambda k: from_arxiv(client, k[6:]) if k.startswith("arxiv:") else from_doi(client, k[4:]), [k for k, _ in picked])
        rows = [dict(key=k, topic=topic, **(record or dict(failed="no record returned"))) for (k, topic), record in zip(picked, records)]
    (ROOT / "metadata/papers_read.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    for r in rows:
        print(r["key"], "|", r["topic"], "|", r.get("title", r.get("failed")), "|", r.get("year"), "|", len(r.get("abstract", "")))


if __name__ == "__main__":
    main()
