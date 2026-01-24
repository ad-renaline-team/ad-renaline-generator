from __future__ import annotations

import asyncio
import json

from app.core.redis_client import get_redis
from app.services.llm.service import LLMService
from app.services.pipeline.dto import PreparedText


async def _load_history(uid: str, key_prefix: str) -> list[dict] | None:
    redis = get_redis()
    raw = await redis.get(f"{key_prefix}:{uid}")
    if raw:
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None
    return None


async def _save_history(uid: str, key_prefix: str, history: list[dict]) -> None:
    redis = get_redis()
    await redis.set(f"{key_prefix}:{uid}", json.dumps(history, ensure_ascii=False))


class TextPreparationService:
    def __init__(self, llm: LLMService):
        self.llm = llm

    async def prepare_async(
        self,
        text_prompt: str,
        languages: list[str],
        uid: str | None = None,
    ) -> PreparedText:
        if text_prompt.strip():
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
        else:
            base_title = "Sample Title"
            base_subtitle = "Sample Subtitle"
            base_body = "Sample body text."
            text_position = "bottom"
            translations = {}

        return PreparedText(
            base_title=base_title,
            base_subtitle=base_subtitle,
            base_body=base_body,
            text_position=text_position,
            translations=translations,
        )

    def prepare(
        self, text_prompt: str, languages: list[str], uid: str | None = None
    ) -> PreparedText:
        return asyncio.run(self.prepare_async(text_prompt, languages, uid=uid))
