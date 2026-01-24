"""Utilities for parsing ComfyUI history responses safely."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from app.core.config import settings
from app.core.logger_config import setup_logger

logger = setup_logger(__name__, "comfyui")


def _extract_output_image_paths(history: dict[str, Any], prompt_id: str) -> list[str]:
    """Extract output image paths from a history response.

    Args:
        history: Full history response from ComfyUI.
        prompt_id: Prompt identifier to extract outputs for.

    Returns:
        List of resolved output image paths under settings.OUTPUT_IMAGES_DIR.
    """
    result: list[str] = []
    output_dir = Path(settings.OUTPUT_IMAGES_DIR)
    for img in _iter_history_images(history, prompt_id):
        filename = img["filename"]
        subfolder = img["subfolder"]
        output_path = _build_output_path(output_dir, filename, subfolder)
        if output_path is None:
            logger.warning(
                "Skipping output image with unsafe path: filename=%s subfolder=%s",
                filename,
                subfolder,
            )
            continue
        result.append(str(output_path))

    return result


def _iter_history_images(history: dict[str, Any], prompt_id: str) -> list[dict[str, str]]:
    """Iterate normalized image entries from a history payload.

    Args:
        history: Full history response from ComfyUI.
        prompt_id: Prompt identifier to extract outputs for.

    Returns:
        List of dicts with keys: filename, subfolder, type.
    """
    prompt_entry = history.get(prompt_id, {})
    outputs = prompt_entry.get("outputs", {})
    if not isinstance(outputs, dict):
        return []

    images_out: list[dict[str, str]] = []
    for _node_id, out in outputs.items():
        if not isinstance(out, dict):
            continue
        images = out.get("images", [])
        if not isinstance(images, list):
            continue

        for img in images:
            if not isinstance(img, dict):
                continue
            filename = img.get("filename")
            if not filename or not isinstance(filename, str):
                continue
            images_out.append(
                {
                    "filename": filename,
                    "subfolder": str(img.get("subfolder") or ""),
                    "type": str(img.get("type") or "output"),
                }
            )

    return images_out


def _sanitize_filename(filename: str) -> Optional[str]:
    """Validate and sanitize a single filename.

    Args:
        filename: Candidate filename from ComfyUI output metadata.

    Returns:
        The filename if safe; otherwise None.
    """
    if not isinstance(filename, str) or not filename:
        return None
    if filename in (".", ".."):
        return None
    if "/" in filename or "\\" in filename or ":" in filename:
        return None
    return filename


def _safe_subfolder(subfolder: str) -> Optional[Path]:
    """Normalize and validate a subfolder path fragment.

    Args:
        subfolder: Raw subfolder string from ComfyUI.

    Returns:
        Safe Path instance (possibly empty) or None if unsafe.
    """
    if not isinstance(subfolder, str):
        return None
    if not subfolder:
        return Path()

    cleaned = subfolder.replace("\\", "/")
    if cleaned.startswith("/") or ":" in cleaned:
        return None

    parts: list[str] = []
    for part in cleaned.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            return None
        parts.append(part)
    return Path(*parts)


def _build_output_path(output_dir: Path, filename: str, subfolder: str) -> Optional[Path]:
    """Construct a safe output path under the given directory.

    Args:
        output_dir: Base directory for output images.
        filename: Output filename from ComfyUI.
        subfolder: Subfolder relative to output_dir.

    Returns:
        Full output path if safe; otherwise None.
    """
    safe_filename = _sanitize_filename(filename)
    safe_subfolder = _safe_subfolder(subfolder)
    if safe_filename is None or safe_subfolder is None:
        return None
    return output_dir / safe_subfolder / safe_filename
