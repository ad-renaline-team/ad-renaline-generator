"""Download helpers for fetching ComfyUI output images."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Optional

from app.core.config import settings
from app.core.logger_config import setup_logger
from .comfyui_errors import ComfyUIConnectionError, ComfyUIRequestError
from .comfyui_history import _build_output_path, _iter_history_images
from .comfyui_transport import ComfyUITransport

logger = setup_logger(__name__, "comfyui")


def download_output_images(
    transport: ComfyUITransport,
    history: dict[str, Any],
    prompt_id: str,
    output_dir: Optional[str | Path] = None,
    overwrite: bool = False,
    retries: int = 3,
    retry_delay: float = 0.5,
    raise_on_error: bool = False,
    errors: Optional[list[str]] = None,
) -> list[str]:
    """Download generated images for a prompt from ComfyUI history.

    Args:
        transport: Transport layer used to build URLs and fetch files.
        history: ComfyUI history payload for the prompt.
        prompt_id: Prompt identifier used in the history response.
        output_dir: Target directory; defaults to settings.OUTPUT_IMAGES_DIR.
        overwrite: Whether to overwrite existing files on disk.
        retries: Maximum number of download attempts per image.
        retry_delay: Sleep duration between retries in seconds.
        raise_on_error: Whether to raise on download failures.
        errors: Optional list to append human-readable error messages.

    Returns:
        List of file paths to downloaded (or existing) images.

    Raises:
        ComfyUIConnectionError: If the server is unreachable and raise_on_error is True.
        ComfyUIRequestError: If ComfyUI returns an HTTP error and raise_on_error is True.
    """
    output_dir_path = Path(output_dir) if output_dir else Path(settings.OUTPUT_IMAGES_DIR)
    output_dir_path.mkdir(parents=True, exist_ok=True)

    downloaded: list[str] = []
    images = _iter_history_images(history, prompt_id)
    for img in images:
        filename = img["filename"]
        subfolder = img["subfolder"]
        img_type = img["type"]
        output_path = _build_output_path(output_dir_path, filename, subfolder)
        if output_path is None:
            logger.warning(
                "Skipping output image with unsafe path: filename=%s subfolder=%s",
                filename,
                subfolder,
            )
            continue

        output_path.parent.mkdir(parents=True, exist_ok=True)
        if output_path.exists() and not overwrite:
            downloaded.append(str(output_path))
            continue

        view_url = transport.build_view_url(filename, subfolder, img_type)
        max_attempts = max(1, retries)
        success = False
        last_error: Optional[Exception] = None
        for attempt in range(1, max_attempts + 1):
            try:
                transport.download_file(view_url, output_path)
                success = True
                break
            except ComfyUIRequestError as e:
                last_error = e
                if e.status_code == 404 and attempt < max_attempts:
                    time.sleep(retry_delay)
                    continue
                if attempt < max_attempts:
                    time.sleep(retry_delay)
                    continue
                if raise_on_error:
                    raise
            except ComfyUIConnectionError as e:
                last_error = e
                if attempt < max_attempts:
                    time.sleep(retry_delay)
                    continue
                if raise_on_error:
                    raise

        if not success:
            message = (
                f"Failed to download image from ComfyUI: filename={filename} "
                f"subfolder={subfolder} url={view_url}"
            )
            if last_error:
                message = f"{message} error={last_error}"
            logger.warning(message)
            if errors is not None:
                errors.append(message)
            continue

        downloaded.append(str(output_path))

    return downloaded
