"""Logging wrapper used across the project.

Provides a single named logger and a helper that optionally mirrors a message
into a list collected for the browser log panel. Application code logs through
here instead of using bare ``print()``.
"""
from __future__ import annotations

import logging

logger = logging.getLogger("kalman_geolife")


def setup_logging(level: int = logging.INFO) -> None:
    """Configure root logging once (idempotent for our purposes)."""
    logging.basicConfig(level=level, format="[%(levelname)s] %(message)s")


def log_info(message: str, web_logs: list[str] | None = None) -> None:
    """Log at INFO; if *web_logs* is provided, also append for the web UI."""
    logger.info(message)
    if web_logs is not None:
        web_logs.append(message)


def log_warning(message: str, web_logs: list[str] | None = None) -> None:
    """Log at WARNING; if *web_logs* is provided, also append for the web UI."""
    logger.warning(message)
    if web_logs is not None:
        web_logs.append(message)
