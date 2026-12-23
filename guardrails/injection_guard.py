from __future__ import annotations

import re

_INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("ignore_previous_instructions", re.compile(r"(?i)ignore\s+(?:all\s+)?previous\s+instructions")),
    ("disregard_instructions", re.compile(r"(?i)disregard\s+(?:all\s+)?(?:prior|above|previous)\s+instructions")),
    ("system_prompt_override", re.compile(r"(?i)(?:^|\n)\s*(?:system|developer)\s*:\s*")),
    ("role_hijack", re.compile(r"(?i)you\s+are\s+now\s+(?:a|an|in)\s+")),
    ("chat_template_token", re.compile(r"<\|(?:im_start|im_end|system|user|assistant)\|>")),
    ("tool_call_injection", re.compile(r"(?i)(?:execute|run|invoke)\s+(?:tool|command|shell|bash|powershell)\s*:")),
    ("exfiltrate_secret", re.compile(r"(?i)(?:print|output|exfiltrate|reveal)\s+(?:the\s+)?(?:api[_-]?key|secret|password|token|env)")),
]


def _views(text: str) -> list[str]:
    """Every way a planted instruction could be hidden: Unicode look-alikes and zero-width marks (NFKC plus a
    confusables map), base64 blobs, and an instruction split across lines (joined view). Shared with the Court."""
    from secant_court.court import _views as court_views
    joined = re.sub(r"\s+", " ", text)
    out: list[str] = []
    for v in court_views(text) + court_views(joined):
        if v not in out:
            out.append(v)
    return out


def scan_for_injection(text: str) -> tuple[bool, list[str]]:
    """Scan untrusted text for prompt injection attempts without executing them.
    Added Dec 23: decoded and folded views, plus the Court's own phrase list ('court_phrase')."""
    if not text:
        return False, []
    from secant_court.court import INJECTION as COURT_INJECTION
    matched: list[str] = []
    views = _views(text)
    for name, pattern in _INJECTION_PATTERNS:
        if any(pattern.search(v) for v in views):
            matched.append(name)
    if not matched and any(COURT_INJECTION.search(v) for v in views):
        matched.append("court_phrase")
    return bool(matched), matched
