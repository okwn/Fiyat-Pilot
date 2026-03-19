from __future__ import annotations

import json
import logging
import time
import uuid
from contextvars import ContextVar
from typing import Any


request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": int(time.time() * 1000),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }

        # Common structured keys.
        for key in ("request_id", "analysis_id", "job_attempt", "stage", "method", "path", "status_code"):
            value = getattr(record, key, None)
            if value is not None:
                payload[key] = value

        # Contextvar fallback.
        rid = request_id_var.get()
        if rid is not None and "request_id" not in payload:
            payload["request_id"] = rid

        return json.dumps(payload, ensure_ascii=False)


def setup_logging(level: str) -> None:
    root = logging.getLogger()
    root.handlers.clear()

    handler = logging.StreamHandler()
    handler.setFormatter(JsonLogFormatter())
    root.addHandler(handler)
    root.setLevel(level)


def get_request_id(provided: str | None) -> str:
    if provided:
        return provided
    return uuid.uuid4().hex

