"""Reading text without a model: error signatures, shared words between a change and an error, and one clock for all timestamps."""
from __future__ import annotations

import re
from datetime import datetime, timezone

from guardrails.redactor import PLACEHOLDER

from .books import BOOKS

_STOP = {"the", "from", "with", "for", "and", "after", "has", "does", "not", "have", "into", "this", "that", "run",
         "please", "again", "try", "due", "new", "error", "failed", "fail", "check", "double", "when", "only", "all",
         "table", "tables", "update", "updated", "return", "returned", "code", "project", "see", "more", "information"}
_NAMED_SECRET = re.compile(rf"(?:[\w.-]{{1,40}}\s{{0,3}}[:=]?\s{{0,3}})?{PLACEHOLDER.pattern}")
_OBJECT_NAME = re.compile(r"[a-z0-9][_.\-/][a-z0-9]")


def _stem(word: str) -> str:
    for suffix, instead in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if len(word) > 4 and word.endswith(suffix):
            return word[: -len(suffix)] + instead
    return word


def tokens(text: str) -> set[str]:
    return {_stem(w) for w in re.findall(r"[a-z]{3,}|\d{2,}", (text or "").lower()) if w not in _STOP}


def _key(word: str) -> str:
    return word[:5] if len(word) >= 5 and not word.isdigit() else word


def _concepts(text: str) -> set[str]:
    """Playbook families whose vocabulary the text uses: 'revoked role' and '403 forbidden' both belong to access."""
    keys = {_key(w) for w in tokens(text)}
    return {book.family for book in BOOKS.all() if keys & book.vocabulary_keys(_key)}


def _without_secrets(text: str) -> str:
    return _NAMED_SECRET.sub(" ", text) if text and "<REDACTED_" in text else text or ""


def _shared(change_text: str, error_text: str) -> set[str]:
    """Words match on their first five letters, so their form does not hide a link. A masked credential describes no change, so it is dropped first,
    and a small number stands in too many texts to say anything."""
    both = {_key(w) for w in tokens(_without_secrets(change_text))} & {_key(w) for w in tokens(_without_secrets(error_text))}
    return {w for w in both if not (w.isdigit() and len(w) < 4)}


def shares_a_word(change_text: str, error_text: str) -> bool:
    return bool(_shared(change_text, error_text))


def bond(change_text: str, error_text: str) -> float:
    """How closely a change names what the error names: the number of shared words, and a half where both speak of the same playbook."""
    return len(_shared(change_text, error_text)) + 0.5 * bool(_concepts(_without_secrets(change_text)) & _concepts(_without_secrets(error_text)))


def only_gives(change_text: str, error_text: str) -> bool:
    """The change only hands out what the error says is missing, so it cannot be the cause: a role that was added refuses nobody."""
    said = {_key(w) for w in tokens(_without_secrets(change_text))}
    form = lambda words: {_key(_stem(w)) for w in words}
    return any(book.gives and book.regex.search(error_text or "") and said & form(book.gives) and not said & form(book.takes) for book in BOOKS.all())


def quotes_error(change_text: str, error_text: str, run: int = 5) -> bool:
    """True when the change copies a run of words from the error verbatim. Object names are not prose, so they break a run."""
    def prose(text: str, mark: str) -> list[str]:
        return re.findall(r"[a-z0-9]+", " ".join(mark if _OBJECT_NAME.search(w) else w for w in (text or "").lower().split()))
    change, error = prose(change_text, "brkchg"), prose(error_text, "brkerr")
    grams = {tuple(error[i:i + run]) for i in range(len(error) - run + 1)}
    return any(tuple(change[i:i + run]) in grams for i in range(len(change) - run + 1))


def family(message: str) -> str | None:
    return next((book.family for book in BOOKS.all() if book.patterns and book.regex.search(message or "")), None)


def signature(message: str) -> str:
    """Error family if known, otherwise the text with its numbers blanked, so unseen error types can still be grouped."""
    return family(message) or "sig:" + re.sub(r"\d+", "#", (message or "").lower())


def norm_ts(value):
    """One clock for every timestamp: naive UTC ISO text, whatever offset or separator the source used."""
    if isinstance(value, datetime):
        moment = value
    elif not isinstance(value, str) or not value:
        return value
    else:
        try:
            moment = datetime.fromisoformat(value.strip().replace(" ", "T", 1).replace("Z", "+00:00"))
        except ValueError:
            return value
    if moment.tzinfo:
        moment = moment.astimezone(timezone.utc).replace(tzinfo=None)
    return moment.isoformat(timespec="seconds")


def seconds_between(later: str, earlier: str) -> float:
    try:
        return (datetime.fromisoformat(later) - datetime.fromisoformat(earlier)).total_seconds()
    except (TypeError, ValueError):
        return float("inf")
