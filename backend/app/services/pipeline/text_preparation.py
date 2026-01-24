from __future__ import annotations

import asyncio
import json

from redis.asyncio import Redis

from app.core.config import settings
from app.services.llm.service import LLMService
from app.services.pipeline.dto import PreparedText


async def _load_history(uid: str, key_prefix: str) -> list[dict] | None:
    async with Redis.from_url(settings.REDIS_URL, decode_responses=True) as redis:
        raw = await redis.get(f"{key_prefix}:{uid}")
        if raw:
            try:
                return json.loads(raw)
            except json.JSONDecodeError:
                return None
        return None


async def _save_history(uid: str, key_prefix: str, history: list[dict]) -> None:
    async with Redis.from_url(settings.REDIS_URL, decode_responses=True) as redis:
        await redis.set(f"{key_prefix}:{uid}", json.dumps(history, ensure_ascii=False))


async def _load_prepared_text(uid: str) -> PreparedText | None:
    async with Redis.from_url(settings.REDIS_URL, decode_responses=True) as redis:
        raw = await redis.get(f"prepared_text:{uid}")
        if raw:
            try:
                data = json.loads(raw)
                return PreparedText(
                    base_title=data.get("base_title", ""),
                    base_subtitle=data.get("base_subtitle", ""),
                    base_body=data.get("base_body", ""),
                    text_position=data.get("text_position", "bottom"),
                    translations=data.get("translations", {}),
                )
            except (json.JSONDecodeError, KeyError):
                return None
        return None


async def _save_prepared_text(uid: str, prepared: PreparedText) -> None:
    async with Redis.from_url(settings.REDIS_URL, decode_responses=True) as redis:
        data = {
            "base_title": prepared.base_title,
            "base_subtitle": prepared.base_subtitle,
            "base_body": prepared.base_body,
            "text_position": prepared.text_position,
            "translations": {
                lang: {
                    "text_title": item.text_title
                    if hasattr(item, "text_title")
                    else item.get("text_title"),
                    "text_subtitle": item.text_subtitle
                    if hasattr(item, "text_subtitle")
                    else item.get("text_subtitle"),
                    "text_body": item.text_body
                    if hasattr(item, "text_body")
                    else item.get("text_body"),
                }
                for lang, item in prepared.translations.items()
            },
        }
        await redis.set(f"prepared_text:{uid}", json.dumps(data, ensure_ascii=False))


class TextPreparationService:
    def __init__(self, llm: LLMService):
        self.llm = llm

    async def prepare_async(
        self,
        text_prompt: str | None,
        languages: list[str],
        uid: str | None = None,
    ) -> PreparedText:
        if not text_prompt or not text_prompt.strip():
            if uid:
                cached = await _load_prepared_text(uid)
                if cached:
                    return cached
            return PreparedText(
                base_title="",
                base_subtitle="",
                base_body="",
                text_position="center",
                translations={},
            )

        copywriter_history = None
        if uid:
            copywriter_history = await _load_history(uid, "copywriter_history")

        copywriter_result, new_copywriter_history = await self.llm.copywrite(
            text_prompt, history=copywriter_history
        )

        if uid:
            await _save_history(uid, "copywriter_history", new_copywriter_history)

        base_title = copywriter_result.text_title or ""
        base_subtitle = copywriter_result.text_subtitle or ""
        base_body = copywriter_result.text_body or ""
        text_position = copywriter_result.text_position or "bottom"

        translate_langs = {lang for lang in languages if lang != "ru"}
        translations = {}
        if translate_langs:
            translator_result = await self.llm.translate(
                copywriter_result, sorted(translate_langs)
            )
            translations = {
                item.language: item for item in translator_result.translations
            }

        prepared = PreparedText(
            base_title=base_title,
            base_subtitle=base_subtitle,
            base_body=base_body,
            text_position=text_position,
            translations=translations,
        )

        if uid:
            await _save_prepared_text(uid, prepared)

        return prepared

    def prepare(
        self, text_prompt: str | None, languages: list[str], uid: str | None = None
    ) -> PreparedText:
        return asyncio.run(self.prepare_async(text_prompt, languages, uid=uid))
