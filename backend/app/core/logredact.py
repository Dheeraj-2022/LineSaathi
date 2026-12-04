"""Keep bearer tokens out of the logs.

Browsers cannot set headers on a WebSocket, so /ws/voice and /ws/events carry the JWT as ?token=...; uvicorn logs that
URL ("WebSocket /ws/events?token=..." on uvicorn.error, request lines on uvicorn.access). In production those lines go
to Cloud Logging, where a token would be a working credential until it expires. This filter rewrites them.
"""
from __future__ import annotations

import logging
import re

_TOKEN = re.compile(r"((?:^|[?&])(?:token|access_token)=)[^&\s\"']+")


def redact(text: str) -> str:
    return _TOKEN.sub(r"\1[redacted]", text)


class RedactTokens(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            msg = record.getMessage()
        except Exception:  # a malformed record is not ours to fix
            return True
        clean = redact(msg)
        if clean != msg:
            record.msg, record.args = clean, ()
        return True


_FILTER = RedactTokens()


def install() -> None:
    """Idempotent: safe to call at import and again after uvicorn has configured its loggers."""
    for name in ("uvicorn.access", "uvicorn.error", "uvicorn"):
        lg = logging.getLogger(name)
        if _FILTER not in lg.filters:
            lg.addFilter(_FILTER)
