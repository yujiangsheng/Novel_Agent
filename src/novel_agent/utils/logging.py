from __future__ import annotations

import logging
from pathlib import Path

from .io import ensure_dir


def setup_logger(log_file: Path, enable_file_logging: bool = True) -> logging.Logger:
    ensure_dir(log_file.parent)
    logger = logging.getLogger("novel_agent")
    logger.setLevel(logging.INFO)

    if logger.handlers:
        return logger

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    if enable_file_logging:
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    return logger
