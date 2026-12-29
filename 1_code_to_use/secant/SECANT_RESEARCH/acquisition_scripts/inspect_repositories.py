"""Inspect repositories from their Git objects: history, tree, licence, readme, data folders, tests and fault scripts.

Clones hold commits and trees only; single files are fetched when they are read. Nothing from a repository is run."""
from __future__ import annotations

import csv
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import httpx

from fetch import AGENT, ROOT

CLONES = ROOT / "sources/github/clones"
PICKED = ROOT / "metadata/picked_repositories.txt"
ENV = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never", "GIT_LFS_SKIP_SMUDGE": "1"}
LICENCES = [("Apache-2.0", r"Apache License\s+Version 2"), ("AGPL-3.0", r"AFFERO GENERAL PUBLIC LICENSE"), ("GPL-3.0", r"GENERAL PUBLIC LICENSE\s+Version 3"), ("GPL-2.0", r"GENERAL PUBLIC LICENSE\s+Version 2"),
            ("MIT", r"Permission is hereby granted, free of charge"), ("BSD", r"Redistribution and use in source and binary forms"), ("MPL-2.0", r"Mozilla Public License"), ("CC-BY-4.0", r"Attribution 4\.0")]
SIGNS = dict(data=r"(^|/)(data|dataset|datasets|raw_data)s?/", tests=r"(^|/)tests?/|_test\.(py|go)$|(^|/)test_", faults=r"chaos|fault|inject", logs=r"\.log(\.gz)?$|(^|/)logs?/", config=r"\.(ya?ml|toml|ini)$", install=r"(^|/)(requirements[^/]*\.txt|pyproject\.toml|setup\.py|environment\.ya?ml|go\.mod|package\.json|Dockerfile)$")


def git(folder: Path | None, *args: str, timeout: int = 100) -> str:
    out = subprocess.run(["git", *(["-C", str(folder)] if folder else []), *args], capture_output=True, env=ENV, timeout=timeout)
    if out.returncode:
        raise RuntimeError(out.stderr.decode("utf-8", "ignore").strip()[-160:])
    return out.stdout.decode("utf-8", "ignore")


def stars(names: list[str]) -> dict[str, dict]:
    found = {}
    with httpx.Client(headers={"User-Agent": AGENT}, timeout=30) as client:
        for i in range(0, len(names), 6):
            r = client.get("https://api.github.com/search/repositories", params=dict(q=" ".join(f"repo:{n}" for n in names[i:i + 6]), per_page=20))
            for x in r.json().get("items", []) if r.status_code == 200 else []:
                found[x["full_name"].lower()] = dict(stars=x["stargazers_count"], open_issues_and_prs=x["open_issues_count"], archived=x["archived"])
    return found


def inspect(name: str, kind: str) -> dict:
    folder, row = CLONES / name.replace("/", "__"), dict(repository=name, url=f"https://github.com/{name}", classification=kind)
    try:
        if not folder.exists():
            git(None, "clone", "-q", "--bare", "--filter=blob:none", "--single-branch", f"https://github.com/{name}.git", str(folder))
        files = git(folder, "ls-tree", "-r", "--name-only", "HEAD").splitlines()
        first, last = git(folder, "log", "--format=%cs", "--reverse").splitlines()[0], git(folder, "log", "-1", "--format=%cs %H").split()
        readme = next((f for f in files if re.fullmatch(r"readme(\.\w+)?", f, re.I)), None)
        licence = next((f for f in files if re.fullmatch(r"(licen[cs]e|copying)(\.\w+)?", f, re.I)), None)
        text = git(folder, "show", f"HEAD:{readme}") if readme else ""
        terms = git(folder, "show", f"HEAD:{licence}") if licence else ""
        seen = {k: [f for f in files if re.search(p, f, re.I)] for k, p in SIGNS.items()}
        out = ROOT / "sources/github/readmes" / f"{folder.name}.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        return row | dict(status="inspected", reason="", commit=last[1], first_commit=first, last_commit=last[0], commits=int(git(folder, "rev-list", "--count", "HEAD")), files=len(files),
                          licence=next((k for k, p in LICENCES if re.search(p, terms, re.I)), "other, see the file" if terms else "none stated"),
                          **{f"{k}_files": len(v) for k, v in seen.items()}, data_examples="; ".join(seen["data"][:3]), fault_examples="; ".join(seen["faults"][:3]), install_examples="; ".join(seen["install"][:3]),
                          data_links="; ".join(sorted(set(re.findall(r"https?://(?:zenodo\.org|doi\.org/10\.5281|figshare\.com|huggingface\.co/datasets|drive\.google\.com|kaggle\.com)[^\s)\"'>\]]*", text)))[:5]))
    except (RuntimeError, subprocess.TimeoutExpired, IndexError) as exc:
        return row | dict(status="failed", reason=str(exc)[-160:])


def main() -> None:
    picked = [tuple(x.strip() for x in line.split(",")) for line in PICKED.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]
    CLONES.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(lambda x: inspect(*x), picked))
    try:
        counted = stars([r["repository"] for r in rows if r["status"] == "inspected"])
    except (httpx.HTTPError, json.JSONDecodeError):
        counted = {}
    for r in rows:
        r |= counted.get(r["repository"].lower(), {}) | dict(inspected_at=datetime.now(UTC).date().isoformat())
    (ROOT / "metadata/repositories_inspected.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with (ROOT / "github_repository_catalog.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for r in rows:
        print(r["status"], r["repository"], r.get("licence", r["reason"]), r.get("commits"), r.get("last_commit"), "data", r.get("data_files"), "faults", r.get("faults_files"), "stars", r.get("stars"), r.get("data_links", "")[:150])


if __name__ == "__main__":
    main()
