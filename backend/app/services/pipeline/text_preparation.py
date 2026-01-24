from __future__ import annotations

import asyncio

from app.services.llm.service import LLMService
from app.services.pipeline.dto import PreparedText


class TextPreparationService:
    def __init__(self, llm: LLMService):
        self.llm = llm

    async def prepare_async(self, text_prompt: str, languages: list[str]) -> PreparedText:
        if text_prompt.strip():
            copywriter_result, _ = await self.llm.copywrite(text_prompt)
            base_title = copywriter_result.text_title or ""
            base_subtitle = copywriter_result.text_subtitle or ""
            base_body = copywriter_result.text_body or ""
            text_position = copywriter_result.text_position

            translate_langs = {lang for lang in languages if lang != "ru"}
            translations = {}
            if translate_langs:
                translator_result = await self.llm.translate(copywriter_result, sorted(translate_langs))
                translations = {item.language: item for item in translator_result.translations}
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

    def prepare(self, text_prompt: str, languages: list[str]) -> PreparedText:
        return asyncio.run(self.prepare_async(text_prompt, languages))
