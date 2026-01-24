from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class GenerateRequest:
    prompt: str
    style: str
    languages: list[str] | None
    images_count: int
    output_prefix: str
    stories_mode: bool = False
    uid: str | None = None


@dataclass
class GenerateResult:
    image_paths: list[str]


@dataclass
class PreparedText:
    base_title: str
    base_subtitle: str
    base_body: str
    text_position: str
    translations: dict[str, Any]
