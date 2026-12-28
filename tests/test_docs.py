"""The documents say what the code does: routes, settings, files, links and published numbers are compared with their source."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from bench import publish
from service.app import create_app
from service.settings import Settings

ROOT = Path(__file__).resolve().parent.parent
PAGES = [ROOT / "README.md", ROOT / "THIRD_PARTY.md", *sorted((ROOT / "docs").glob("*.md"))]
HISTORY = {"01_project_intelligence_report.md", "02_transformation_plan.md", "transformation_ledger.md"}  # these name files that are gone, on purpose
CODE = [p for folder in ("agent", "bench", "claims", "collector", "demo", "dual_llm", "guardrails", "harness", "ingest", "report", "schemas", "secant_court", "service", "telemetry", "tools")
        for p in (ROOT / folder).rglob("*.py")]


def _text(page: Path) -> str:
    return page.read_text(encoding="utf-8")


def _anchors(page: Path) -> set[str]:
    titles = re.findall(r"^#+ (.+)$", re.sub(r"```.*?```", "", _text(page), flags=re.S), re.M)
    return {re.sub(r"[^\w\- ]", "", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t).lower()).strip().replace(" ", "-") for t in titles}


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.name)
def test_every_link_leads_somewhere(page):
    for target in re.findall(r"\]\(([^)\s]+)\)|(?:src|srcset)=\"([^\"\s]+)\"", _text(page)):
        target = target[0] or target[1]
        if re.match(r"https?://|mailto:", target):
            continue
        name, _, anchor = target.partition("#")
        file = (page.parent / name).resolve() if name else page
        assert file.exists(), f"{page.name} links to {target}"
        if anchor and file.suffix == ".md":
            assert anchor in _anchors(file), f"{page.name} links to {target}"


@pytest.mark.parametrize("page", [p for p in PAGES if p.name not in HISTORY], ids=lambda p: p.name)
def test_every_file_named_in_a_document_exists(page):
    named = re.findall(r"`((?:[\w.-]+/)*[\w.-]+\.(?:py|yaml|yml|json|js|sh|ps1|toml|css|sql))(?:::\w+)?`", _text(page))
    places = [ROOT, ROOT / "secant_court", ROOT / "tests", ROOT / "docs"]
    produced = {"approval_package.json", "evidence_store.json", "reasoning_trace.json", "usage.json", "secant.yaml", "ledger.json", "alert.json", "jobs.json", "runs.json", "changes.json",
                "metrics.json", "sql.json", "source.json", "scale.json", "models.json", "used_by.json"}
    missing = [n for n in named if n not in produced and not any((place / n).exists() for place in places)]
    assert not missing, f"{page.name}: {sorted(set(missing))}"


def test_the_api_document_lists_exactly_the_routes_there_are(tmp_path):
    schema = create_app(Settings(data=tmp_path, hosts=["localhost"])).openapi()
    offered = {(method.upper(), path) for path, methods in schema["paths"].items() for method in methods}
    written = set(re.findall(r"^\| (GET|POST|PATCH|PUT|DELETE) \| `([^`]+)` \|", _text(ROOT / "docs" / "api.md"), re.M))
    assert written == offered


def test_every_setting_the_code_reads_is_explained():
    used = {name for path in CODE for name in re.findall(r"[\"'](SECANT_[A-Z_]+)[\"']", _text(path))}
    example, setup = _text(ROOT / ".env.example"), _text(ROOT / "docs" / "setup.md")
    assert used == set(re.findall(r"SECANT_[A-Z_]+", example)), "the settings in the code and in .env.example differ"
    assert not [name for name in used if f"`{name}`" not in setup]


def test_filling_an_empty_table_leaves_the_text_after_it_alone():
    page = "<!-- table engine -->\n<!-- end -->\n\nWhat it means.\n\n<!-- table wrong -->\n\nold\n\n<!-- end -->\n"
    once = publish.filled(page)
    assert "What it means." in once and "old" not in once and once.count("<!-- end -->") == 2 and publish.filled(once) == once


def test_no_published_number_was_typed_by_hand():
    for page in publish.PAGES:
        assert publish.filled(_text(page)) == _text(page), f"run: python -m bench.publish tables  ({page.name})"
    assert json.loads(_text(publish.RESULTS / "summary.json")) == publish.summary(), "run: python -m bench.publish tables  (summary.json, which the console shows)"
