"""
ComfyUI Client Module
Professional API client for interacting with ComfyUI from FastAPI applications.
"""
from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Optional
try:
    import websocket
    HAS_WEBSOCKET = True
except ImportError:
    websocket = None
    HAS_WEBSOCKET = False

from .comfyui_downloader import download_output_images as _download_output_images
from .comfyui_errors import (
    ComfyUIClientError,
    ComfyUIConnectionError,
    ComfyUIProtocolError,
    ComfyUIRequestError,
    ComfyUITimeoutError,
)
from .comfyui_history import _extract_output_image_paths
from .comfyui_transport import ComfyUITransport


@dataclass
class QueuePromptResponse:
    """Structured response for a queued ComfyUI prompt."""

    prompt_id: str
    raw_response: dict[str, Any] = field(repr=False)

    @classmethod
    def from_response(cls, response: dict[str, Any]) -> "QueuePromptResponse":
        """Parse and validate a queue response payload.

        Args:
            response: JSON response from the ComfyUI /prompt endpoint.

        Returns:
            QueuePromptResponse containing the prompt_id and raw payload.

        Raises:
            ComfyUIProtocolError: If the response is missing or invalid.
        """
        if not isinstance(response, dict):
            raise ComfyUIProtocolError(f"Expected dict response, got {type(response)}")

        prompt_id = response.get("prompt_id")
        if not prompt_id or not isinstance(prompt_id, str):
            raise ComfyUIProtocolError(f"Missing or invalid prompt_id in response: {response}")

        return cls(prompt_id=prompt_id, raw_response=response)


@dataclass
class CompletionResult:
    """Result metadata for a completed prompt execution."""

    prompt_id: str
    history: dict[str, Any]
    completed_at: datetime
    started_at: datetime
    duration_ms: int

    @property
    def is_success(self) -> bool:
        """Return True if the prompt has output images in history."""
        return bool(self.history.get(self.prompt_id, {}).get("outputs"))

    @property
    def output_images(self) -> list[str]:
        """Return output image paths extracted from history."""
        return _extract_output_image_paths(self.history, self.prompt_id)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the result to a JSON-friendly dictionary."""
        return {
            "prompt_id": self.prompt_id,
            "history": self.history,
            "completed_at": self.completed_at.isoformat(),
            "started_at": self.started_at.isoformat(),
            "duration_ms": self.duration_ms,
            "is_success": self.is_success,
            "output_images": self.output_images,
        }


class WaitMode(Enum):
    """Waiting strategy for prompt completion."""

    AUTO = "auto"
    WEBSOCKET = "ws"
    POLLING = "poll"


ProgressCallback = Callable[[str, int, int], None]

__all__ = [
    "ComfyUIClient",
    "ComfyUIClientError",
    "ComfyUIConnectionError",
    "ComfyUIProtocolError",
    "ComfyUIRequestError",
    "ComfyUITimeoutError",
    "CompletionResult",
    "ProgressCallback",
    "QueuePromptResponse",
    "WaitMode",
    "run_workflow",
]


class ComfyUIClient:
    """High-level client for interacting with a ComfyUI server."""

    def __init__(
        self,
        server_address: str = "127.0.0.1:8188",  # ComfyUI default port
        http_timeout: float = 30.0,
        poll_interval: float = 0.5,
        default_wait_timeout: Optional[float] = 300.0,
    ):
        """Initialize the ComfyUI client configuration.

        Args:
            server_address: Host and port for ComfyUI (default: 127.0.0.1:8188).
            http_timeout: Timeout for HTTP requests in seconds.
            poll_interval: Polling interval for queue checks in seconds.
            default_wait_timeout: Default timeout for waiting on completion.
        """
        self.server_address = server_address
        self.protocol = "http"
        self.ws_protocol = "ws"
        self.client_id = str(uuid.uuid4())
        self.http_timeout = http_timeout
        self.poll_interval = poll_interval
        self.default_wait_timeout = default_wait_timeout
        self._transport = ComfyUITransport(
            server_address=self.server_address,
            http_timeout=self.http_timeout,
            protocol=self.protocol,
            ws_protocol=self.ws_protocol,
        )

    def queue_prompt(self, workflow: dict[str, Any]) -> QueuePromptResponse:
        """Submit a workflow to ComfyUI for execution.

        Args:
            workflow: ComfyUI workflow JSON structure.

        Returns:
            QueuePromptResponse with prompt_id and raw response.

        Raises:
            ComfyUIProtocolError: If the workflow or response is invalid.
            ComfyUIRequestError: If ComfyUI returns an HTTP error.
            ComfyUIConnectionError: If the server is unreachable.
        """
        url = self._transport.build_url("prompt")
        payload = {"prompt": workflow, "client_id": self.client_id}

        try:
            data = json.dumps(payload).encode("utf-8")
        except (TypeError, ValueError) as e:
            raise ComfyUIProtocolError(f"Failed to serialize workflow: {e}") from e

        response = self._transport.request_json(url, data)
        return QueuePromptResponse.from_response(response)

    def get_history(self, prompt_id: str) -> dict[str, Any]:
        """Fetch ComfyUI history for a specific prompt."""
        return self._transport.request_json(self._transport.build_url(f"history/{prompt_id}"))

    def get_queue(self) -> dict[str, Any]:
        """Fetch the current ComfyUI queue state."""
        return self._transport.request_json(self._transport.build_url("queue"))

    def wait_for_completion(
        self,
        prompt_id: str,
        mode: WaitMode = WaitMode.AUTO,
        timeout: Optional[float] = None,
        on_progress: Optional[ProgressCallback] = None,
    ) -> CompletionResult:
        """Wait until a prompt completes and return the result metadata.

        Args:
            prompt_id: Prompt identifier returned by queue_prompt.
            mode: Waiting strategy (auto, websocket, or polling).
            timeout: Maximum wait time in seconds.
            on_progress: Optional callback invoked with progress updates.

        Returns:
            CompletionResult with timing, history, and output paths.

        Raises:
            ComfyUITimeoutError: If the wait exceeds the timeout.
            ComfyUIConnectionError: If the server is unreachable.
            ComfyUIRequestError: If ComfyUI returns an HTTP error.
        """
        if timeout is None:
            timeout = self.default_wait_timeout
        if timeout is None:
            timeout = 300.0

        started_at = datetime.now()

        if mode == WaitMode.WEBSOCKET and HAS_WEBSOCKET:
            history = self._wait_websocket(prompt_id, timeout, on_progress)
        elif mode == WaitMode.POLLING:
            history = self._wait_polling(prompt_id, timeout, on_progress)
        else:
            history = (
                self._wait_websocket(prompt_id, timeout, on_progress)
                if HAS_WEBSOCKET
                else self._wait_polling(prompt_id, timeout, on_progress)
            )

        completed_at = datetime.now()
        duration_ms = int((completed_at - started_at).total_seconds() * 1000)

        return CompletionResult(
            prompt_id=prompt_id,
            history=history,
            completed_at=completed_at,
            started_at=started_at,
            duration_ms=duration_ms,
        )

    def _wait_history_ready(
        self,
        prompt_id: str,
        timeout: Optional[float],
        poll_interval: float = 0.2,
    ) -> dict[str, Any]:
        """Wait until history contains the prompt_id.

        Args:
            prompt_id: Prompt identifier to wait for.
            timeout: Maximum wait time in seconds.
            poll_interval: Sleep duration between checks.

        Returns:
            History response including the prompt entry.

        Raises:
            ComfyUITimeoutError: If history is not ready before timeout.
        """
        start_time = time.time()
        effective_timeout = 5.0 if timeout is None else max(0.0, timeout)

        while True:
            try:
                history = self.get_history(prompt_id)
            except ComfyUIConnectionError:
                history = {}

            if prompt_id in history:
                return history

            if (time.time() - start_time) >= effective_timeout:
                raise ComfyUITimeoutError(
                    f"History not ready for prompt {prompt_id} after {effective_timeout:.1f}s"
                )

            time.sleep(poll_interval)

    def download_output_images(
        self,
        history: dict[str, Any],
        prompt_id: str,
        output_dir: Optional[str | Path] = None,
        overwrite: bool = False,
        retries: int = 3,
        retry_delay: float = 0.5,
        raise_on_error: bool = False,
        errors: Optional[list[str]] = None,
    ) -> list[str]:
        """Download output images from a history payload.

        Args:
            history: ComfyUI history response.
            prompt_id: Prompt identifier to extract output images for.
            output_dir: Target directory for downloaded files.
            overwrite: Whether to overwrite existing files.
            retries: Number of download attempts per image.
            retry_delay: Delay between retries in seconds.
            raise_on_error: Whether to raise on download failure.
            errors: Optional list to append error messages.

        Returns:
            List of local file paths for downloaded images.
        """
        return _download_output_images(
            transport=self._transport,
            history=history,
            prompt_id=prompt_id,
            output_dir=output_dir,
            overwrite=overwrite,
            retries=retries,
            retry_delay=retry_delay,
            raise_on_error=raise_on_error,
            errors=errors,
        )

    def upload_image(
        self,
        file_path: str | Path,
        subfolder: str = "input",
        endpoint: str = "upload/image",
        overwrite: bool = True,
    ) -> dict[str, Any]:
        """Upload an image file to ComfyUI.

        Args:
            file_path: Path to a local image file.
            subfolder: Target subfolder inside ComfyUI input storage.
            endpoint: Upload endpoint path.
            overwrite: Whether to overwrite an existing file.

        Returns:
            Parsed JSON response describing the upload.

        Raises:
            FileNotFoundError: If file_path does not exist.
            ComfyUIRequestError: If ComfyUI returns an HTTP error.
            ComfyUIConnectionError: If the server is unreachable.
            ComfyUIProtocolError: If the response body is invalid JSON.
        """
        path = Path(file_path)
        return self._transport.upload_image(
            file_path=path,
            subfolder=subfolder,
            endpoint=endpoint,
            overwrite=overwrite,
        )

    def _wait_websocket(
        self,
        prompt_id: str,
        timeout: Optional[float],
        on_progress: Optional[ProgressCallback] = None,
    ) -> dict[str, Any]:
        """Wait for completion using ComfyUI WebSocket updates.

        Args:
            prompt_id: Prompt identifier to wait for.
            timeout: Maximum wait time in seconds.
            on_progress: Optional callback invoked with progress updates.

        Returns:
            History response including the prompt entry.

        Raises:
            ComfyUIConnectionError: If WebSocket support is unavailable.
            ComfyUITimeoutError: If the wait exceeds the timeout.
        """
        if websocket is None:
            raise ComfyUIConnectionError("WebSocket library not available")

        ws_url = self._transport.build_ws_url(self.client_id)

        try:
            ws = websocket.create_connection(ws_url, timeout=timeout)
        except Exception:
            return self._wait_polling(prompt_id, timeout, on_progress)

        start_time = time.time()

        try:
            while True:
                if timeout and (time.time() - start_time) > timeout:
                    raise ComfyUITimeoutError(f"WebSocket wait timeout ({timeout}s)")

                if timeout:
                    remaining = timeout - (time.time() - start_time)
                    receive_timeout = max(0.1, min(1.0, remaining))
                else:
                    receive_timeout = 1.0
                ws.settimeout(receive_timeout)

                try:
                    message = ws.recv()
                except websocket.WebSocketTimeoutException:
                    continue
                except websocket.WebSocketConnectionClosedException:
                    break

                if not message:
                    continue

                try:
                    data = json.loads(message)
                except json.JSONDecodeError:
                    continue

                msg_type = data.get("type")

                if msg_type == "progress" and on_progress:
                    pd = data.get("data", {})
                    on_progress(prompt_id, int(pd.get("value", 0)), int(pd.get("max", 100)))

                elif msg_type == "executing":
                    node = data.get("data", {}).get("node")
                    if node is None:
                        break
        finally:
            ws.close()

        history_timeout = None
        if timeout is not None:
            history_timeout = max(0.0, timeout - (time.time() - start_time))

        return self._wait_history_ready(prompt_id, history_timeout)

    def _wait_polling(
        self,
        prompt_id: str,
        timeout: Optional[float],
        on_progress: Optional[ProgressCallback] = None,
    ) -> dict[str, Any]:
        """Wait for completion by polling the queue and history.

        Args:
            prompt_id: Prompt identifier to wait for.
            timeout: Maximum wait time in seconds.
            on_progress: Optional callback invoked with queue position updates.

        Returns:
            History response including the prompt entry.

        Raises:
            ComfyUITimeoutError: If the wait exceeds the timeout.
        """
        start_time = time.time()
        last_progress_time = start_time

        while True:
            now = time.time()
            if timeout and (now - start_time) > timeout:
                raise ComfyUITimeoutError(f"Polling wait timeout ({timeout}s)")

            try:
                queue = self.get_queue()
                running = queue.get("queue_running", [])
                pending = queue.get("queue_pending", [])

                in_queue = any(item[1] == prompt_id for item in running + pending if len(item) > 1)
                if not in_queue:
                    history = self.get_history(prompt_id)
                    if prompt_id in history:
                        return history

                if on_progress and (now - last_progress_time) > 2.0:
                    total = len(running) + len(pending)
                    position = next(
                        (i for i, item in enumerate(running + pending) if len(item) > 1 and item[1] == prompt_id),
                        total,
                    )
                    on_progress(prompt_id, position, max(total, 1))
                    last_progress_time = now

            except ComfyUIConnectionError:
                pass

            time.sleep(self.poll_interval)


def run_workflow(
    workflow_path: str | Path,
    server_address: str = "127.0.0.1:8188",  # ComfyUI default port
    wait: bool = True,
    wait_mode: WaitMode = WaitMode.AUTO,
    wait_timeout: Optional[float] = None,
    on_progress: Optional[ProgressCallback] = None,
    download_images: bool = True,
    download_dir: Optional[str | Path] = None,
    download_overwrite: bool = False,
) -> dict[str, Any]:
    """Run a workflow JSON file against a ComfyUI server.

    Args:
        workflow_path: Path to the workflow JSON file.
        server_address: Host and port of ComfyUI.
        wait: Whether to wait for completion.
        wait_mode: Waiting strategy (auto, websocket, or polling).
        wait_timeout: Maximum wait time in seconds.
        on_progress: Optional callback for progress updates.
        download_images: Whether to download output images.
        download_dir: Optional directory for downloaded images.
        download_overwrite: Whether to overwrite existing images.

    Returns:
        Dictionary containing prompt_id, history, and output image paths.

    Raises:
        FileNotFoundError: If workflow_path does not exist.
        ComfyUIRequestError: If ComfyUI returns an HTTP error.
        ComfyUIConnectionError: If the server is unreachable.
        ComfyUIProtocolError: If ComfyUI returns invalid JSON.
        ComfyUITimeoutError: If waiting for completion times out.
    """
    workflow_path = Path(workflow_path)

    if not workflow_path.exists():
        raise FileNotFoundError(f"Workflow file not found: {workflow_path}")

    with workflow_path.open("r", encoding="utf-8") as f:
        workflow = json.load(f)

    client = ComfyUIClient(server_address)
    queued = client.queue_prompt(workflow)

    if not wait:
        return {"prompt_id": queued.prompt_id, "raw_response": queued.raw_response}

    result = client.wait_for_completion(
        queued.prompt_id,
        mode=wait_mode,
        timeout=wait_timeout,
        on_progress=on_progress,
    )
    payload = result.to_dict()
    if download_images:
        download_errors: list[str] = []
        payload["output_images"] = client.download_output_images(
            history=result.history,
            prompt_id=result.prompt_id,
            output_dir=download_dir,
            overwrite=download_overwrite,
            errors=download_errors,
        )
        if download_errors:
            payload["output_image_errors"] = download_errors
    return payload
