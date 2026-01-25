"""
Centralized logger configuration for the project.
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path


def _find_repo_root(start: Path) -> Path:
    """
    Find repository root by looking for pyproject.toml / docker-compose.yml / .git.
    Falls back to 'start' if nothing found.
    """
    for p in (start, *start.parents):
        if (
            (p / "pyproject.toml").exists()
            or (p / "docker-compose.yml").exists()
            or (p / ".git").exists()
        ):
            return p
    return start


def setup_logger(name: str, prefix: str = "app") -> logging.Logger:
    """
    Configure module logger with file and console handlers.

    Handlers:
        - File: DEBUG level, writes to <repo_root>/logs/{prefix}_{timestamp}.log
        - Console: WARNING level
    """
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # If already configured, don't add handlers again
    if logger.handlers:
        return logger

    repo_root = _find_repo_root(Path(__file__).resolve())
    logs_dir = repo_root / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    log_file = logs_dir / f"{prefix}_{timestamp}.log"

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s - %(levelname)s - %(name)s - %(message)s")
    )
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(
        logging.Formatter("%(levelname)s - %(name)s - %(message)s")
    )
    logger.addHandler(console_handler)

    logger.propagate = False
    return logger
