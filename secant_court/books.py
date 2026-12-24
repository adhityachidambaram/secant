"""The Court's view of the playbooks: one YAML file per failure class in playbooks/, shared with the agent."""
from __future__ import annotations

import re
from collections.abc import Callable
from functools import cached_property
from pathlib import Path

import yaml

from schemas.playbook_schema import CourtRules

PLAYBOOK_DIR = Path(__file__).resolve().parent.parent / "playbooks"
FALLBACK_DOMAIN = "unclassified: generic fallback playbook"


class Book(CourtRules):
    file: str = ""

    @cached_property
    def regex(self) -> re.Pattern[str]:
        return re.compile("|".join(self.patterns or ["(?!x)x"]), re.I)

    @cached_property
    def _keys(self) -> dict:
        return {}

    def vocabulary_keys(self, key: Callable[[str], str]) -> set[str]:
        if "keys" not in self._keys:
            self._keys["keys"] = {key(w) for w in self.link_words}
        return self._keys["keys"]


class _Shelf:
    """The loaded playbooks, read once."""

    def __init__(self, folder: Path) -> None:
        self._folder, self._books = folder, None

    def all(self) -> list[Book]:
        if self._books is None:
            self._books = load_playbooks(self._folder)
        return self._books

    def for_family(self, family: str | None) -> Book | None:
        return next((b for b in self.all() if b.family == family), None)

    def for_domain(self, domain: str | None) -> Book | None:
        return next((b for b in self.all() if b.domain == domain), None)


def load_playbooks(folder: str | Path = PLAYBOOK_DIR) -> list[Book]:
    books = []
    for file in sorted(Path(folder).glob("*.yaml")):
        rules = (yaml.safe_load(file.read_text(encoding="utf-8")) or {}).get("court")
        if rules:
            books.append(Book.model_validate({**rules, "file": file.name}))
    return books


BOOKS = _Shelf(PLAYBOOK_DIR)


def domain_of(kind: str, sub: str | None) -> str:
    books = BOOKS.all()
    for book in books:
        if ((kind in ("change", "rule") and sub in book.suspect_kinds) or (kind == "shared" and sub and sub == book.shared_by)
                or (kind == "job" and sub == book.family)):
            return book.domain
    return books[0].domain if kind == "job" and books else FALLBACK_DOMAIN
