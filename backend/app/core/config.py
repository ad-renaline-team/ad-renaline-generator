from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _getenv(key: str, default: str) -> str:
    value = os.getenv(key)
    return value if value is not None and value != "" else default


def _as_path(value: str) -> Path:
    """
    If env value is absolute -> use as is.
    If relative -> resolve relative to BASE_DIR (project root).
    """
    p = Path(value)
    return p if p.is_absolute() else (BASE_DIR / p)


# Project root (the process is started from repo root)
BASE_DIR: Path = Path.cwd().resolve()

# Logs directory
LOGS_DIR: Path = _as_path(_getenv("LOGS_DIR", "logs"))

# Templates directory (by default same as workflows dir)
WORKFLOW_TEMPLATES_DIR: Path = _as_path(_getenv("WORKFLOW_TEMPLATES_DIR", "configs/workflows/comfy/templates"))
# Generated workflows output directory
GENERATED_WORKFLOWS_DIR: Path = _as_path(_getenv("GENERATED_WORKFLOWS_DIR", "configs/workflows/comfy/generated"))

# Directory where ComfyUI saves output images (mounted/accessible to backend)
OUTPUT_IMAGES_DIR: Path = _as_path(_getenv("OUTPUT_IMAGES_DIR", "data/output"))
