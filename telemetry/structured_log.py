"""One JSON object per line on stderr: easy to ship, easy to search. Text is masked before it is written."""
from __future__ import annotations

import json
import logging
import os
import sys
from datetime import datetime, timezone

from guardrails.redactor import SemanticRedactor

_STANDARD = set(vars(logging.makeLogRecord({}))) | {"message", "asctime", "taskName"}


class JsonFormatter(logging.Formatter):
    def __init__(self) -> None:
        super().__init__()
        self._redactor = SemanticRedactor()

    def format(self, record: logging.LogRecord) -> str:
        entry = dict(at=datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec="milliseconds"), level=record.levelname,
                     logger=record.name, message=record.getMessage(), **{k: v for k, v in vars(record).items() if k not in _STANDARD})
        if record.exc_info:
            entry["error"] = self.formatException(record.exc_info)
        return self._redactor.redact_text(json.dumps(entry, default=str, ensure_ascii=False))


def configure_logging(level: str | None = None) -> None:
    """Send every secant.* logger to stderr as JSON. SECANT_LOG_LEVEL sets how much; the default is WARNING."""
    logger = logging.getLogger("secant")
    logger.setLevel((level or os.environ.get("SECANT_LOG_LEVEL") or "WARNING").upper())
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.propagate = False
