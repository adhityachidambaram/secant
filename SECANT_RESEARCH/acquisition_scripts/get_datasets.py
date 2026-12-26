"""Public datasets with a stated licence, from their official records, checked against the checksums published there.

python acquisition_scripts/get_datasets.py [--only 14590730] [--list]
Interrupted downloads continue where they stopped. The files stay on this computer: raw_datasets/ is not redistributed."""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter

import httpx

from fetch import AGENT, ROOT, Item, fetch

WANTED = json.loads((ROOT / "metadata/datasets_wanted.json").read_text(encoding="utf-8"))
OPEN = ("cc-by-4.0", "cc-by-sa-4.0", "cc0-1.0", "mit", "mit-license", "apache-2.0", "apache2.0", "bsd-3-clause")


def record(number: str) -> dict:
    r = httpx.get(f"https://zenodo.org/api/records/{number}", headers={"User-Agent": AGENT}, timeout=40, follow_redirects=True)
    r.raise_for_status()
    return r.json()


def huggingface(name: str, want: dict) -> list[Item]:
    """Files of one dataset. Large files are listed there with their SHA-256."""
    found, url = [], f"https://huggingface.co/api/datasets/{name}/tree/main?recursive=true&limit=1000"
    while url:
        r = httpx.get(url, headers={"User-Agent": AGENT}, timeout=60, follow_redirects=True)
        r.raise_for_status()
        found += [f for f in r.json() if f["type"] == "file" and re.search(want["keep"], f["path"])]
        url = r.links.get("next", {}).get("url")
    return [Item(f"huggingface:{name}/{f['path']}", f"https://huggingface.co/datasets/{name}/resolve/main/{f['path']}", f"raw_datasets/{want['folder']}/{f['path']}", "dataset", want["licence"],
                 f"sha256:{f['lfs']['oid']}" if f.get("lfs") else "") for f in found]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default="")
    ap.add_argument("--list", action="store_true", help="show the records and their files, download nothing")
    a = ap.parse_args()
    items, records = [], {}
    for number, want in WANTED["zenodo"].items():
        if a.only and number not in a.only.split(","):
            continue
        found = record(number)
        meta, licence = found["metadata"], (found["metadata"].get("license") or {}).get("id", "none")
        records[number] = dict(title=meta["title"], doi=found.get("doi"), licence=licence, published=meta.get("publication_date"), creators=[c["name"] for c in meta.get("creators", [])], access=meta.get("access_right"),
                               files={f["key"]: dict(bytes=f["size"], checksum=f["checksum"]) for f in found.get("files", [])})
        if a.list or licence not in OPEN or meta.get("access_right") != "open":
            print(number, licence, meta.get("access_right"), json.dumps(records[number]["files"])[:600])
            continue
        for f in found["files"]:
            if want["files"] == "all" or f["key"] in want["files"]:
                items.append(Item(f"zenodo:{number}/{f['key']}", f["links"]["self"], f"raw_datasets/{want['folder']}/{f['key']}", "dataset", licence, f["checksum"]))
    mirrored = [i for name, want in WANTED["huggingface"].items() if not a.only or name in a.only.split(",") for i in huggingface(name, want)]
    mirrored += [Item(f"github:{name}/{f}", f"https://raw.githubusercontent.com/{name}/HEAD/{f}", f"raw_datasets/{want['folder']}/{f}", "dataset", want["licence"])
                 for name, want in WANTED["github"].items() if not a.only or name in a.only.split(",") for f in want["files"]]
    out = ROOT / "metadata/zenodo_records.json"
    out.write_text(json.dumps((json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}) | records, indent=1), encoding="utf-8", newline="\n")
    if mirrored and not a.list:
        rows = fetch(mirrored, workers=8, timeout=60, retry_failed=True, per_site=8).values()
        print(len(rows), "files,", sum(r.bytes for r in rows) // 10**6, "MB,", Counter((r.status, r.checksum_ok) for r in rows), flush=True)
    for r in fetch(items, workers=3, timeout=60, retry_failed=True, keep_each=True, per_site=3).values():
        print(r.status, r.bytes, r.checksum_ok, r.id, r.reason, flush=True)


if __name__ == "__main__":
    main()
