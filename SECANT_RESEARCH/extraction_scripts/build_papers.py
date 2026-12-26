"""Joins the public record of each paper with our notes. Every note comes from the abstract; where the abstract is silent the table says so.

python SECANT_RESEARCH/extraction_scripts/build_papers.py"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    lines = (ROOT / "metadata/paper_readings.psv").read_text(encoding="utf-8").splitlines()
    notes = {line.split("|")[0]: dict(zip(lines[0].split("|"), line.split("|"), strict=True)) for line in lines[1:]}
    rows, silent = [], []
    for p in json.loads((ROOT / "metadata/papers_read.json").read_text(encoding="utf-8")):
        note = notes.pop(p["key"].split(":", 1)[1], None)
        if "title" not in p or not note:
            silent.append(p["key"])
            continue
        code = sorted({u.rstrip(".,)") for u in re.findall(r"https?://(?:www\.)?(?:github\.com|gitlab\.com)/\S+", f"{p['abstract']} {p.get('comment', '')}")})
        given = bool(code) or bool(re.search(r"(code|dataset|data)[^.]{0,60}(available|release|open.source)", p["abstract"], re.I))
        rows.append(dict(title=p["title"], authors="; ".join(p["authors"]), year=p["year"], venue=p.get("venue", ""), doi=p["doi"], url=p["url"], topic=p["topic"], problem=note["problem"], dataset=note["data"], architecture=note["method"], input_modalities=note["inputs"], output=note["output"], evaluation_metrics=note["measures"], experimental_results=note["result"],
                         baselines=note["compared_with"], limitations=note["limits"], reproducibility="code or data announced in the abstract" if given else "not stated in the abstract", github="; ".join(code) or "not stated in the abstract", applicability_to_secant=note["use_for_secant"], read="abstract and public record", record_from=p["record_from"]))
    if silent or notes:
        raise SystemExit(f"no record or no notes: {silent} {list(notes)}")
    with (ROOT / "research_paper_catalog.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "papers", min(r["year"] for r in rows), max(r["year"] for r in rows))


if __name__ == "__main__":
    main()
