import json

from .client import ModelProvider
from .prompts import PromptManager
from .schemas import (
    CopywriterResult,
    DecomposerResult,
    StoryboarderResult,
    TranslatorResult,
)


class LLMService:
    """Service for LLM-powered banner generation pipeline.

    Provides decomposition of user prompts, copywriting generation,
    translation, and story series expansion using YandexGPT.

    Attributes:
        _provider: Model provider for API calls.
        _prompts: Prompt manager for template rendering.
    """

    def __init__(self):
        """Initializes the service with model provider and prompt manager."""
        self._provider = ModelProvider()
        self._prompts = PromptManager()

    async def decompose(
        self,
        user_prompt: str,
        history: list[dict] | None = None,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> tuple[DecomposerResult, list[dict]]:
        """Decomposes user prompt into image and text components.

        Args:
            user_prompt: Raw user request for banner generation.
            history: Previous messages or None for first request.
            temperature: Sampling temperature (lower = more precise).
            max_tokens: Maximum tokens for output.

        Returns:
            Tuple of (DecomposerResult, updated messages history).

        Raises:
            ValueError: If model response cannot be parsed.
        """
        if history is None:
            messages = [
                {"role": "system", "content": self._prompts.get_decomposer_prompt()},
            ]
        else:
            messages = history.copy()

        messages.append({"role": "user", "content": user_prompt})

        content = await self._provider.generate(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        messages.append({"role": "assistant", "content": content})

        return DecomposerResult.from_content(content), messages

    async def copywrite(
        self,
        text_prompt: str,
        history: list[dict] | None = None,
        temperature: float = 0.8,
        max_tokens: int = 1024,
    ) -> tuple[CopywriterResult, list[dict]]:
        """Generates advertising copy for banner.

        Args:
            text_prompt: Product/service information or follow-up request.
            history: Previous messages or None for first request.
            temperature: Sampling temperature (higher = more creative).
            max_tokens: Maximum tokens for output.

        Returns:
            Tuple of (CopywriterResult, updated messages history).

        Raises:
            ValueError: If model response cannot be parsed.
        """
        if history is None:
            messages = [
                {"role": "system", "content": self._prompts.get_copywriter_prompt()},
            ]
        else:
            messages = history.copy()

        messages.append({"role": "user", "content": text_prompt})

        content = await self._provider.generate(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        messages.append({"role": "assistant", "content": content})

        return CopywriterResult.from_content(content), messages

    async def translate(
        self,
        copy: CopywriterResult,
        languages: list[str],
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> TranslatorResult:
        """Translates advertising copy to target languages.

        Args:
            copy: Original copywriter result to translate.
            languages: List of target language codes, max 3 (e.g., ["en", "de", "fr"]).
            temperature: Sampling temperature (lower = more precise).
            max_tokens: Maximum tokens for output.

        Returns:
            TranslatorResult with translations for each requested language.

        Raises:
            ValueError: If more than 3 languages requested or parse error.
        """
        if len(languages) > 3:
            raise ValueError("Maximum 3 languages allowed")

        if not languages:
            return TranslatorResult(translations=[])

        user_content = json.dumps(
            {
                "text_title": copy.text_title,
                "text_subtitle": copy.text_subtitle,
                "text_body": copy.text_body,
                "languages": languages,
            },
            ensure_ascii=False,
        )

        messages = [
            {"role": "system", "content": self._prompts.get_translator_prompt()},
            {"role": "user", "content": user_content},
        ]

        content = await self._provider.generate(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return TranslatorResult.from_content(content)

    async def storyboard(
        self,
        user_prompt: str,
        temperature: float = 0.5,
        max_tokens: int = 2048,
    ) -> StoryboarderResult:
        """Expands user prompt into 5 story prompts for banner series.

        Args:
            user_prompt: Raw user request for story series.
            temperature: Sampling temperature (balanced for creativity).
            max_tokens: Maximum tokens for output.

        Returns:
            StoryboarderResult with 5 story prompts.

        Raises:
            ValueError: If model response cannot be parsed.
        """
        messages = [
            {"role": "system", "content": self._prompts.get_storyboarder_prompt()},
            {"role": "user", "content": user_prompt},
        ]

        content = await self._provider.generate(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return StoryboarderResult.from_content(content)
