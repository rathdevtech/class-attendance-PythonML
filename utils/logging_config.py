from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

from utils.paths import LOGS_DIR, ensure_directories


def configure_logging() -> None:
    ensure_directories()
    log_path = LOGS_DIR / "attendance_app.log"
    handler = RotatingFileHandler(log_path, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    if not any(isinstance(existing, RotatingFileHandler) for existing in root_logger.handlers):
        root_logger.addHandler(handler)
