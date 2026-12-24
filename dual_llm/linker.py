"""Q-LLM link proposals: which recorded change could have caused an error, judged by meaning instead of shared words.

The model has no tools and may only weigh a list the code built, so text planted in a commit or a log can at worst select an
existing change, which the Court then tests. A small model's prose is unreliable, so its probabilities are read instead:
  - averaged over every rotation of the options, which cancels its preference for a position;
  - compared with its choice for an empty error, which cancels its preference for an option.
A change is proposed only when both views put it first, and the first by a clear margin over every other option.
"""
from __future__ import annotations

import math
import re
from functools import lru_cache
from pathlib import Path

from dual_llm.llm_client import _model_config, load_prompt, option_probabilities

MARGIN = 2.0  # natural-log units, about 7 to 1; set on the development outages only
MAX_ERRORS = 2
MAX_CHANGES = 8
NONE = "none of these"
EMPTY_ERROR = "the job failed"
_FLOOR = 1e-4


@lru_cache(maxsize=64)
def _scores(error: str, options: tuple[str, ...]) -> dict[str, float] | None:
    """Mean log-probability of each option over every rotation. None when the model does not answer."""
    letters = [chr(65 + i) for i in range(len(options))]
    total = dict.fromkeys(options, 0.0)
    for shift in range(len(options)):
        order = options[shift:] + options[:shift]
        listing = "\n".join(f"{letter}. {text}" for letter, text in zip(letters, order))
        probs = option_probabilities(f"{load_prompt('linker_v1')}\n\n<data>\nError: {error}\n\nChanges:\n{listing}\n</data>\nLetter:", letters)
        if probs is None:
            return None
        for letter, text in zip(letters, order):
            total[text] += math.log(max(probs.get(letter, 0.0), _FLOOR)) / len(options)
    return total


def choose(error: str, changes: list[str]) -> str | None:
    """The one change the model ties to this error, or None."""
    changes, error = [re.sub(r"[<>]", " ", c) for c in changes], re.sub(r"[<>]", " ", error)  # no text can close the data block
    options = (*dict.fromkeys(changes), NONE)
    seen, empty = _scores(error, options), _scores(EMPTY_ERROR, options)
    if seen is None or empty is None:
        return None
    first, second = sorted(options, key=seen.get, reverse=True)[:2]
    corrected = max(options, key=lambda o: seen[o] - empty[o])
    return first if first != NONE and first == corrected and seen[first] - seen[second] >= MARGIN else None


def links_may_settle() -> bool:
    """Off until the configured model shows 0 confidently wrong answers as the links arm of bench/models.py."""
    return bool(_model_config().get("links_may_settle", False))


def propose_links(folder: str | Path) -> dict[str, list[str]]:
    """{change id: [error signatures]}. Empty when no model answers or it is not clear."""
    from guardrails.injection_guard import is_injection
    from secant_court.bundle import Bundle
    from secant_court.words import signature
    with Bundle(folder) as bundle:
        redact = bundle.redactor.redact_text
        day, fired = bundle.alert["day"], bundle.alert["fired_at"]
        recent = sorted((c for c in bundle.changes if c["at"] <= fired and not is_injection(c["summary"])), key=lambda c: c["at"])[-MAX_CHANGES:]
        text = {re.sub(r"[<>]", " ", redact(f"[{c['kind']}] {c['target']}: {c['summary']}")): c["id"] for c in recent}
        errors: dict[str, str] = {}
        for run in bundle.runs:
            if run["day"] == day and run["status"] not in ("SUCCESS", "SKIPPED") and run["error"] and not is_injection(run["error"]):
                errors.setdefault(signature(run["error"]), redact(run["error"]))
    links: dict[str, list[str]] = {}
    for kind, error in list(errors.items())[:MAX_ERRORS]:
        picked = choose(error, list(text)) if text else None
        if picked:
            links.setdefault(text[picked], []).append(kind)
    return links
