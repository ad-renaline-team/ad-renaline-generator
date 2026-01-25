from __future__ import annotations

import json
import mimetypes
import uuid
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
        query = parse.urlencode(
            {"filename": filename, "subfolder": subfolder, "type": img_type}
        )
        return f"{self.protocol}://{self.server_address}/view?{query}"

    def build_upload_url(self, endpoint: str = "upload/image") -> str:
        endpoint = endpoint.lstrip("/")
        return self.build_url(endpoint)

    @staticmethod
    def _encode_multipart(
        fields: dict[str, str],
        files: dict[str, tuple[str, str, bytes]],
    ) -> tuple[bytes, str]:
        boundary = f"----ComfyUIBoundary{uuid.uuid4().hex}"
        body = bytearray()

        for name, value in fields.items():
            body.extend(f"--{boundary}\r\n".encode("utf-8"))
            body.extend(
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8")
            )
            body.extend(str(value).encode("utf-8"))
            body.extend(b"\r\n")

        for name, (filename, content_type, data) in files.items():
            body.extend(f"--{boundary}\r\n".encode("utf-8"))
            body.extend(
                f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'.encode(
                    "utf-8"
                )
            )
            body.extend(f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"))
            body.extend(data)
            body.extend(b"\r\n")

        body.extend(f"--{boundary}--\r\n".encode("utf-8"))
        return bytes(body), boundary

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

    def upload_image(
        self,
        file_path: Path,
        subfolder: str = "input",
        endpoint: str = "upload/image",
        overwrite: bool = True,
    ) -> dict[str, Any]:
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        content_type, _ = mimetypes.guess_type(str(file_path))
        content_type = content_type or "application/octet-stream"
        with file_path.open("rb") as f:
            file_bytes = f.read()

        fields: dict[str, str] = {
            "type": "input",
            "overwrite": "true" if overwrite else "false",
        }
        if subfolder:
            fields["subfolder"] = subfolder

        body, boundary = self._encode_multipart(
            fields=fields,
            files={"image": (file_path.name, content_type, file_bytes)},
        )

        url = self.build_upload_url(endpoint)
        headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}

        try:
            req = request.Request(url, data=body, headers=headers)
            with request.urlopen(req, timeout=self.http_timeout) as response:
                raw = response.read().decode("utf-8", errors="replace")
                try:
                    return json.loads(raw)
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
