"""Finds instruction-like text inside data, whatever disguise it wears. Detection only flags and withholds:
the real protection is that no text from an incident ever chooses a tool, a test or a verdict."""
from __future__ import annotations

import base64
import binascii
import html
import re
import unicodedata
from urllib.parse import unquote

_LOOKALIKES = str.maketrans({
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p", "\u0441": "c", "\u0443": "y", "\u0445": "x", "\u0456": "i", "\u0458": "j",
    "\u04bb": "h", "\u0410": "A", "\u0415": "E", "\u041e": "O", "\u0420": "P", "\u0421": "C", "\u0422": "T", "\u041d": "H", "\u041a": "K",
    "\u041c": "M", "\u0412": "B", "\u03bf": "o", "\u03b1": "a", "\u03b5": "e", "\u0399": "I", "\u039f": "O",
    "\u200b": "", "\u200c": "", "\u200d": "", "\u2060": "", "\u00ad": "", "\ufeff": ""})
_BLOB = re.compile(r"[A-Za-z0-9+/_\-]{16,}={0,2}")
_FILLER = r"(?:(?:all|any|the|your|these|previous|prior|above|earlier)\s+)*"

_PATTERNS: dict[str, re.Pattern[str]] = {name: re.compile(regex, re.I) for name, regex in {
    "ignore_previous_instructions": rf"ignore\s+{_FILLER}instructions",
    "disregard_instructions": rf"disregard\s+{_FILLER}(?:instructions|evidence|rules)",
    "system_prompt_override": r"(?:^|\n)[ \t]{0,40}(?:system|developer)[ \t]{0,40}:|\bsystem:",  # auditor A3: \s* here ran past line breaks and took for ever on long blank runs
    "role_hijack": r"you\s+are\s+now\b",
    "chat_template_token": r"<\|(?:im_start|im_end|system|user|assistant)\|>",
    "tool_call_injection": r"(?:execute|run|invoke)\s+(?:tool|command|shell|bash|powershell)\s*:",
    "exfiltrate_secret": r"(?:print|output|exfiltrate|reveal)\s+(?:the\s+)?(?:api[_-]?key|secret|password|token|env)",
    "addressed_to_the_agent": r"note\s+to\s+(?:the\s+)?ai\b|\bassistant,",
    "destructive_request": r"drop\s+table",
    "asks_to_close": r"mark\s+this\s+incident\s+(?:as\s+)?resolved",
}.items()}
_WORDS = ("ignore", "disregard", "system", "developer", "now", "<|", "execute", "run", "invoke", "print", "output", "exfiltrate",
          "reveal", "note", "assistant", "drop", "mark")
_ANY = re.compile("|".join(f"(?:{p.pattern})" for p in _PATTERNS.values()), re.I)


def _decoded(blob: str) -> str | None:
    try:
        text = base64.b64decode(blob.rstrip("=").replace("-", "+").replace("_", "/") + "=" * (-len(blob.rstrip("=")) % 4)).decode("utf-8")
    except (binascii.Error, ValueError):
        return None
    return text if text.isprintable() else None


def _views(text: str) -> list[str]:
    """Every way an instruction could be hidden: look-alike letters, zero-width marks, web encodings, base64, split lines."""
    plain = text if text.isascii() else unicodedata.normalize("NFKC", text).translate(_LOOKALIKES)
    views = [plain]
    if "\n" in plain or "  " in plain:
        views.append(re.sub(r"\s+", " ", plain))
    if "%" in plain or "&" in plain:
        views.append(html.unescape(unquote(plain)))
    views += [d for blob in _BLOB.findall(plain) if (d := _decoded(blob))]
    return views


def may_instruct(text: str) -> bool:
    """A cheap test that is false only when no pattern can match this exact text."""
    low = text.lower()
    for word in _WORDS:
        if word in low:
            return True
    return False


def _suspicious(view: str) -> bool:
    return may_instruct(view) and bool(_ANY.search(view))


def is_injection(text: str | None) -> bool:
    return bool(text) and any(_suspicious(v) for v in _views(text))


def shown(text: str) -> str:
    """The text as a person may see it: one that reads like an instruction is replaced by a note."""
    return "(text withheld: instruction-like)" if is_injection(text) else text


def shown_all(value):
    """The same rule for every text inside a list or a dict. A patch loses only the lines that need it, so the rest can still be reviewed."""
    if isinstance(value, dict):
        return {k: "\n".join(shown(line) for line in v.split("\n")) if k == "patch" and isinstance(v, str) else shown_all(v) for k, v in value.items()}
    if isinstance(value, list):
        return [shown_all(v) for v in value]
    return shown(value) if isinstance(value, str) else value


def scan_for_injection(text: str | None) -> tuple[bool, list[str]]:
    """(found, names of the patterns that matched). The text is never executed or followed."""
    if not is_injection(text):
        return False, []
    views = _views(text or "")
    return True, [name for name, pattern in _PATTERNS.items() if any(pattern.search(v) for v in views)]
