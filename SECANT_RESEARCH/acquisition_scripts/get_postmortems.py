"""Pages where a company explains its own incident, found through public lists, provider index pages and a hand-picked list.

Pages are kept on this computer only (sources/ is not redistributed): the catalogue holds the address, the checksum and our own wording."""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from fetch import ROOT, Item, fetch

INDEX = ROOT / "sources/postmortems/index"
LISTS = dict(danluu="https://raw.githubusercontent.com/danluu/post-mortems/master/README.md", snakescott="https://raw.githubusercontent.com/snakescott/awesome-tech-postmortems/master/README.md")
PROVIDERS = dict(
    aws=("https://aws.amazon.com/premiumsupport/technology/pes/", r"aws\.amazon\.com/message/|/message/\d"),
    google=("https://status.cloud.google.com/summary", r"incidents/[A-Za-z0-9]{12,}$"),
    github=("https://github.blog/tag/github-availability-report/", r"github-availability-report-[a-z]+-\d{4}/$"),
    cloudflare=("https://blog.cloudflare.com/tag/post-mortem/", r"^/[a-z0-9-]*(outage|incident|post-mortem)[a-z0-9-]*/$"))
PICKED = (ROOT / "metadata/picked_postmortems.txt")
SKIP = re.compile(r"twitter\.com|youtube\.com|/github\.com/[^/]+/?$|kitchensoap\.com/?$|learningfromincidents|wikipedia\.org|\.pdf$|web\.archive\.org", re.I)


def name(url: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", urlsplit(url).netloc.removeprefix("www.").lower()) + "-" + hashlib.sha256(url.encode()).hexdigest()[:10]


def links() -> dict[str, dict]:
    pages = {k: Item(f"index:{k}", u, f"sources/postmortems/index/{k}.md", "index") for k, u in LISTS.items()} | {k: Item(f"index:{k}", u, f"sources/postmortems/index/{k}.html", "index") for k, (u, _) in PROVIDERS.items()}
    fetch(pages.values(), retry_failed=True)
    found: dict[str, dict] = {}

    def add(url: str, via: str, label: str = "") -> None:
        url = url.split("#")[0].strip()
        if url.startswith("http") and not SKIP.search(url):
            found.setdefault(url, dict(url=url, via=via, label=label))

    for line in (INDEX / "danluu.md").read_text(encoding="utf-8").splitlines():
        if m := re.match(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", line):
            add(m[2], "danluu/post-mortems", m[1])
    body = (INDEX / "snakescott.md").read_text(encoding="utf-8").split("## Postmortems")[-1].split("## Studies")[0]
    for label, url in re.findall(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", body):
        if urlsplit(url).path.strip("/"):
            add(url, "snakescott/awesome-tech-postmortems", label)
    for k, (base, pattern) in PROVIDERS.items():
        text = (INDEX / f"{k}.html").read_text(encoding="utf-8", errors="ignore")
        for url in sorted({*re.findall(r'href=\\?"([^"\\]+)', text), *re.findall(r"https?://aws\.amazon\.com/message/[\w-]+/?", text)}):
            if re.search(pattern, url) and not re.search(r"-(uk-ua|[a-z]{2}-[a-z]{2})/$", url):
                add(urljoin(base, url), base)
    for line in PICKED.read_text(encoding="utf-8").splitlines() if PICKED.exists() else ():
        if line.strip() and not line.startswith("#"):
            add(line.strip(), "picked by the team")
    return found


def main() -> None:
    found = links()
    items = {u: Item(f"page:{name(u)}", u, f"sources/postmortems/pages/{name(u)}.html", "postmortem_page", "copyright of the publisher; kept locally, not redistributed") for u in found}
    rows = fetch(items.values(), workers=24, timeout=12)
    for url, item in items.items():
        found[url] |= dict(id=item.id, file=item.path, status=rows[item.id].status, reason=rows[item.id].reason)
    (ROOT / "metadata/postmortem_links.json").write_text(json.dumps(list(found.values()), indent=1), encoding="utf-8", newline="\n")
    print(len(found), Counter(f["status"] for f in found.values()), Counter(Path(f["via"]).name for f in found.values()))


if __name__ == "__main__":
    main()
