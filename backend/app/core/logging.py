"""Logging configuration.

JSON logs play well with Aliyun SLS (FC's default log target) — fields
become indexable instead of being trapped in unparseable text blobs.
"""
from __future__ import annotations

import logging
import sys

from pythonjsonlogger import jsonlogger


def configure_logging(level: str = "INFO") -> None:
    """Configure root logger to emit single-line JSON records."""
    root = logging.getLogger()
    # Idempotent — useful when uvicorn reloads
    if root.handlers:
        return

    handler = logging.StreamHandler(stream=sys.stdout)
    fmt = jsonlogger.JsonFormatter(
        "%(asctime)s %(levelname)s %(name)s %(message)s",
        rename_fields={"asctime": "ts", "levelname": "level"},
    )
    handler.setFormatter(fmt)
    root.addHandler(handler)
    root.setLevel(level.upper())

    # Quiet down noisy libs
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
