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


def scan_for_injection(text: str) -> tuple[bool, list[str]]:
    """Scan untrusted text for prompt injection attempts without executing them."""
    if not text:
        return False, []
    matched: list[str] = []
    for name, pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            matched.append(name)
    return bool(matched), matched
