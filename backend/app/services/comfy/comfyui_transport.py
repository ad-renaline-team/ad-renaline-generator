from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional
from urllib import error, parse, request

from .comfyui_errors import (
    ComfyUIConnectionError,
    ComfyUIProtocolError,
    ComfyUIRequestError,
)


class ComfyUITransport:
    def __init__(
        self,
        server_address: str,
        http_timeout: float,
        protocol: str = "http",
        ws_protocol: str = "ws",
    ):
        self.server_address = server_address
        self.http_timeout = http_timeout
        self.protocol = protocol
        self.ws_protocol = ws_protocol

    def build_url(self, endpoint: str) -> str:
        return f"{self.protocol}://{self.server_address}/{endpoint}"

    def build_ws_url(self, client_id: str) -> str:
        return f"{self.ws_protocol}://{self.server_address}/ws?clientId={client_id}"

    def build_view_url(self, filename: str, subfolder: str, img_type: str) -> str:
        query = parse.urlencode({"filename": filename, "subfolder": subfolder, "type": img_type})
        return f"{self.protocol}://{self.server_address}/view?{query}"

    def request_json(self, url: str, data: Optional[bytes] = None) -> dict[str, Any]:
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
            raise ComfyUIRequestError(e.code, body, f"HTTP {e.code}: {body}") from e

        except (error.URLError, ConnectionError, TimeoutError) as e:
            raise ComfyUIConnectionError(
                f"Cannot connect to ComfyUI at {self.server_address}: {e}"
            ) from e

    def download_file(self, url: str, target_path: Path) -> None:
        tmp_path = target_path.with_suffix(f"{target_path.suffix}.part")
        try:
            with request.urlopen(url, timeout=self.http_timeout) as response:
                with tmp_path.open("wb") as f:
                    while True:
                        chunk = response.read(1024 * 1024)
                        if not chunk:
                            break
                        f.write(chunk)
            tmp_path.replace(target_path)
        except error.HTTPError as e:
            try:
                body = e.read().decode("utf-8", errors="replace")
            except Exception:
                body = ""
            raise ComfyUIRequestError(e.code, body, f"HTTP {e.code}: {body}") from e
        except (error.URLError, ConnectionError, TimeoutError) as e:
            raise ComfyUIConnectionError(
                f"Cannot connect to ComfyUI at {self.server_address}: {e}"
            ) from e
        finally:
            if tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    pass
