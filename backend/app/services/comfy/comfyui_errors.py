"""Custom exceptions raised by the ComfyUI client and helpers."""
from __future__ import annotations


class ComfyUIClientError(Exception):
    """Base exception for all ComfyUI client errors."""


class ComfyUIConnectionError(ComfyUIClientError):
    """Raised when ComfyUI is unreachable (network/DNS/timeout)."""


class ComfyUIRequestError(ComfyUIClientError):
    """Raised when ComfyUI returns HTTP 4xx/5xx errors."""

    def __init__(self, status_code: int, body: str, message: str = ""):
        """Initialize an HTTP error with response details.

        Args:
            status_code: HTTP status code returned by ComfyUI.
            body: Response body (decoded to text where possible).
            message: Optional override for the exception message.
        """
        self.status_code = status_code
        self.body = body
        super().__init__(message or f"ComfyUI request failed with status {status_code}")


class ComfyUIProtocolError(ComfyUIClientError):
    """Raised for protocol violations (malformed JSON, missing required fields)."""


class ComfyUITimeoutError(ComfyUIClientError):
    """Raised when waiting for completion times out."""
