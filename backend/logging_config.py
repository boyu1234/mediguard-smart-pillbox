"""Structured JSON logging with automatic secret/PII redaction (G5 & G6)."""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SENSITIVE_PATTERNS = [
    re.compile(r"(Bearer\s+)[A-Za-z0-9\-_\.=]+", re.IGNORECASE),
    re.compile(r'("?(?:password|token|api_token|secret|authorization|x-device-token)"?\s*[:=]\s*"?)([^",\s\}]+)', re.IGNORECASE),
]


def redact_sensitive_text(text: str) -> str:
    """Mask passwords, bearer tokens, and device API keys before writing logs."""
    result = text
    result = SENSITIVE_PATTERNS[0].sub(r"\1[REDACTED]", result)
    result = SENSITIVE_PATTERNS[1].sub(r"\1[REDACTED]", result)
    return result


class JsonRedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_sensitive_text(record.getMessage()),
        }
        for key in ("request_id", "actor", "action", "status", "error_code"):
            if hasattr(record, key):
                val = getattr(record, key)
                payload[key] = redact_sensitive_text(str(val))
        if record.exc_info:
            payload["exception"] = redact_sensitive_text(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False)


def setup_logging(log_file: Path) -> logging.Logger:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("mediguard")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = JsonRedactingFormatter()

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    logger.propagate = False
    return logger
