"""Offline submission preflight. Run from the repository root with python -m bench.submission."""
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from pypdf import PdfReader

from bench.level2_verify import check_reports
from secant_court.court import run_info


class ReviewLinks(HTMLParser):
    def __init__(self, index: Path):
        super().__init__()
        self.index = index
        self.broken = []

    def handle_starttag(self, tag, attrs):
        link = dict(attrs).get("href")
        if tag == "a" and link:
            url = urlsplit(link)
            if not url.scheme and not (self.index.parent / unquote(url.path)).is_file():
                self.broken.append(link)


def verify_submission(root: Path):
    files = ["README.md", "agent/graph.py", "frontend/package.json", "docs/secant_slides.pdf",
             "docs/design_document.pdf", "docs/usage_declaration.md", "docs/secant_demo.mp4",
             "level2/index.html", "level2/approval.schema.json", "level2/results.json"]
    missing = [name for name in files if not (root / name).is_file() or not (root / name).stat().st_size]
    if missing:
        raise ValueError(f"Missing or empty files {missing}")
    if not 1 <= len(PdfReader(root / "docs/design_document.pdf").pages) <= 4:
        raise ValueError("Check design document length")
    if not PdfReader(root / "docs/secant_slides.pdf").pages:
        raise ValueError("Empty slide deck")
    folder = root / "level2"
    links = ReviewLinks(folder / "index.html")
    links.feed(links.index.read_text(encoding="utf-8"))
    if links.broken:
        raise ValueError(f"Broken review links {links.broken}")
    declaration = (root / "docs/usage_declaration.md").read_text(encoding="utf-8")
    rows = json.loads((folder / "results.json").read_text())["rows"]
    current = run_info()["code_config_sha256"]
    for row in rows:
        case = row["case"]
        if not (folder / "inputs" / case / "alert.json").is_file():
            raise ValueError(f"Missing incident input {case}")
        package = json.loads((folder / "reports" / case / "approval_package.json").read_text(encoding="utf-8"))
        fingerprint = package["court"]["run"]["code_config_sha256"]
        if fingerprint != current or fingerprint not in declaration:
            raise ValueError(f"Undeclared engine for {case}")
    check_reports(folder)
    print(f"Submission files, local links and {len(rows)} reports verified.")


if __name__ == "__main__":
    verify_submission(Path.cwd())
