from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from app.core.config import settings
from app.core.logger_config import setup_logger

logger = setup_logger(__name__, "comfyui")


def _extract_output_image_paths(history: dict[str, Any], prompt_id: str) -> list[str]:
    """
    Convert ComfyUI history outputs into absolute-ish paths on the backend host,
    using OUTPUT_IMAGES_DIR from config.

    ComfyUI usually returns items like:
      history[prompt_id]["outputs"][<node_id>]["images"] = [
        {"filename": "...png", "subfolder": "...", "type": "output"}
      ]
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


def _iter_history_images(
    history: dict[str, Any], prompt_id: str
) -> list[dict[str, str]]:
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
    if not isinstance(filename, str) or not filename:
        return None
    if filename in (".", ".."):
        return None
    if "/" in filename or "\\" in filename or ":" in filename:
        return None
    return filename


def _safe_subfolder(subfolder: str) -> Optional[Path]:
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


def _build_output_path(
    output_dir: Path, filename: str, subfolder: str
) -> Optional[Path]:
    safe_filename = _sanitize_filename(filename)
    safe_subfolder = _safe_subfolder(subfolder)
    if safe_filename is None or safe_subfolder is None:
        return None
    return output_dir / safe_subfolder / safe_filename
