"""Which part of a platform is a text about? 'getaddrinfo EAI_AGAIN' and 'smaller resolver fleet' share no word and are both about name resolution.
And what does a change promise about the numbers? The words are in config/concerns.yaml and config/notices.yaml. They order leads and prove nothing, so
no verdict and no band rests on them."""
from __future__ import annotations

import re
from collections.abc import Iterable
from functools import cached_property, lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

CONFIG = Path(__file__).resolve().parent.parent / "config"
FILE, NOTICES = CONFIG / "concerns.yaml", CONFIG / "notices.yaml"


class Concern(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    parts: frozenset[str]
    errors: tuple[str, ...]
    late: bool = False

    @cached_property
    def said(self) -> re.Pattern[str]:
        return re.compile("|".join(self.errors), re.I)


@lru_cache(maxsize=1)
def concerns() -> tuple[Concern, ...]:
    return tuple(Concern.model_validate(c) for c in yaml.safe_load(FILE.read_text(encoding="utf-8")))


def of_errors(errors: Iterable[str]) -> dict[str, Concern]:
    said = [e for e in errors if e]
    return {c.name: c for c in concerns() if any(c.said.search(e) for e in said)}


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z][a-z0-9]+", (text or "").lower()))


def of_change(text: str) -> set[str]:
    return {c.name for c in concerns() if _words(text) & c.parts}


@lru_cache(maxsize=1)
def _notices() -> dict[str, frozenset[str]]:
    return {k: frozenset(v) for k, v in yaml.safe_load(NOTICES.read_text(encoding="utf-8")).items()}


def surprise(text: str) -> int:
    """How unexpected it is that this change moves a total: 0 when it promised to change nothing, 2 when it announced another number, 1 when it said neither."""
    said = _words(text)
    return 0 if said & _notices()["nothing_changes"] else 2 if said & _notices()["numbers_change"] else 1
