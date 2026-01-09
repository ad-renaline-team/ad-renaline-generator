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
from urllib import error, request

try:
    import websocket
    HAS_WEBSOCKET = True
except ImportError:
    websocket = None
    HAS_WEBSOCKET = False

from app.core.config import OUTPUT_IMAGES_DIR
from app.core.logger_config import setup_logger

logger = setup_logger(__name__, "comfyui")


class ComfyUIClientError(Exception):
    """Base exception for all ComfyUI client errors."""


class ComfyUIConnectionError(ComfyUIClientError):
    """Raised when ComfyUI is unreachable (network/DNS/timeout)."""


class ComfyUIRequestError(ComfyUIClientError):
    """Raised when ComfyUI returns HTTP 4xx/5xx errors."""
    def __init__(self, status_code: int, body: str, message: str = ""):
        self.status_code = status_code
        self.body = body
        super().__init__(message or f"ComfyUI request failed with status {status_code}")


class ComfyUIProtocolError(ComfyUIClientError):
    """Raised for protocol violations (malformed JSON, missing required fields)."""


class ComfyUITimeoutError(ComfyUIClientError):
    """Raised when waiting for completion times out."""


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
    prompt_entry = history.get(prompt_id, {})
    outputs = prompt_entry.get("outputs", {})
    if not isinstance(outputs, dict):
        return result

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
            subfolder = img.get("subfolder") or ""
            if not filename or not isinstance(filename, str):
                continue

            # OUTPUT_IMAGES_DIR is where ComfyUI output is mounted/available to backend
            path = Path(OUTPUT_IMAGES_DIR) / subfolder / filename if subfolder else Path(OUTPUT_IMAGES_DIR) / filename
            result.append(str(path))

    return result


@dataclass
class QueuePromptResponse:
    prompt_id: str
    raw_response: dict[str, Any] = field(repr=False)

    @classmethod
    def from_response(cls, response: dict[str, Any]) -> "QueuePromptResponse":
        if not isinstance(response, dict):
            raise ComfyUIProtocolError(f"Expected dict response, got {type(response)}")

        prompt_id = response.get("prompt_id")
        if not prompt_id or not isinstance(prompt_id, str):
            raise ComfyUIProtocolError(f"Missing or invalid prompt_id in response: {response}")

        return cls(prompt_id=prompt_id, raw_response=response)


@dataclass
class CompletionResult:
    prompt_id: str
    history: dict[str, Any]
    completed_at: datetime
    started_at: datetime
    duration_ms: int

    @property
    def is_success(self) -> bool:
        return bool(self.history.get(self.prompt_id, {}).get("outputs"))

    @property
    def output_images(self) -> list[str]:
        return _extract_output_image_paths(self.history, self.prompt_id)

    def to_dict(self) -> dict[str, Any]:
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
    AUTO = "auto"
    WEBSOCKET = "ws"
    POLLING = "poll"


ProgressCallback = Callable[[str, int, int], None]


class ComfyUIClient:
    def __init__(
        self,
        server_address: str = "127.0.0.1:8188",  # ComfyUI default port
        http_timeout: float = 30.0,
        poll_interval: float = 0.5,
        default_wait_timeout: Optional[float] = None,
    ):
        self.server_address = server_address
        self.protocol = "http"
        self.ws_protocol = "ws"
        self.client_id = str(uuid.uuid4())
        self.http_timeout = http_timeout
        self.poll_interval = poll_interval
        self.default_wait_timeout = default_wait_timeout

    def _build_url(self, endpoint: str) -> str:
        return f"{self.protocol}://{self.server_address}/{endpoint}"

    def _build_ws_url(self) -> str:
        return f"{self.ws_protocol}://{self.server_address}/ws?clientId={self.client_id}"

    def _make_request(self, url: str, data: Optional[bytes] = None) -> dict[str, Any]:
        headers = {"Content-Type": "application/json"} if data else {}

        try:
            req = request.Request(url, data=data, headers=headers)
            with request.urlopen(req, timeout=self.http_timeout) as response:
                body = response.read().decode("utf-8")
                try:
                    return json.loads(body)
                except json.JSONDecodeError as e:
                    raise ComfyUIProtocolError(f"Invalid JSON response: {e}") from e

        except error.HTTPError as e:
            try:
                body = e.read().decode("utf-8", errors="replace")
            except Exception:
                body = ""
            raise ComfyUIRequestError(e.code, body, f"HTTP {e.code}: {body[:200]}") from e

        except (error.URLError, ConnectionError, TimeoutError) as e:
            raise ComfyUIConnectionError(f"Cannot connect to ComfyUI at {self.server_address}: {e}") from e

    def queue_prompt(self, workflow: dict[str, Any]) -> QueuePromptResponse:
        url = self._build_url("prompt")
        payload = {"prompt": workflow, "client_id": self.client_id}

        try:
            data = json.dumps(payload).encode("utf-8")
        except (TypeError, ValueError) as e:
            raise ComfyUIProtocolError(f"Failed to serialize workflow: {e}") from e

        response = self._make_request(url, data)
        return QueuePromptResponse.from_response(response)

    def get_history(self, prompt_id: str) -> dict[str, Any]:
        return self._make_request(self._build_url(f"history/{prompt_id}"))

    def get_queue(self) -> dict[str, Any]:
        return self._make_request(self._build_url("queue"))

    def wait_for_completion(
        self,
        prompt_id: str,
        mode: WaitMode = WaitMode.AUTO,
        timeout: Optional[float] = None,
        on_progress: Optional[ProgressCallback] = None,
    ) -> CompletionResult:
        if timeout is None:
            timeout = self.default_wait_timeout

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

    def _wait_websocket(
        self,
        prompt_id: str,
        timeout: Optional[float],
        on_progress: Optional[ProgressCallback] = None,
    ) -> dict[str, Any]:
        if websocket is None:
            raise ComfyUIConnectionError("WebSocket library not available")

        ws_url = self._build_ws_url()

        try:
            ws = websocket.create_connection(ws_url, timeout=timeout)
        except Exception:
            return self._wait_polling(prompt_id, timeout, on_progress)

        start_time = time.time()

        try:
            while True:
                if timeout and (time.time() - start_time) > timeout:
                    raise ComfyUITimeoutError(f"WebSocket wait timeout ({timeout}s)")

                receive_timeout = min(1.0, timeout - (time.time() - start_time)) if timeout else 1.0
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

        return self.get_history(prompt_id)

    def _wait_polling(
        self,
        prompt_id: str,
        timeout: Optional[float],
        on_progress: Optional[ProgressCallback] = None,
    ) -> dict[str, Any]:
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
) -> dict[str, Any]:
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
    return result.to_dict()
