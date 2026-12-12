"""Consistent application logging."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from enterpriseiq.config.settings import get_settings

_CONFIGURED = False


def configure_logging(level: str | None = None) -> None:
    global _CONFIGURED
    settings = get_settings()
    log_level = (level or settings.log_level).upper()
    log_dir = settings.resolve(settings.logs_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "enterpriseiq.log"

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root = logging.getLogger()
    root.setLevel(log_level)

    if not _CONFIGURED:
        stream_handler = logging.StreamHandler(sys.stdout)
        stream_handler.setFormatter(formatter)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        root.handlers.clear()
        root.addHandler(stream_handler)
        root.addHandler(file_handler)
        _CONFIGURED = True
    else:
        root.setLevel(log_level)


def get_logger(name: str) -> logging.Logger:
    if not _CONFIGURED:
        configure_logging()
    return logging.getLogger(name)


def log_file_path() -> Path:
    settings = get_settings()
    return settings.resolve(settings.logs_dir) / "enterpriseiq.log"
