import json

from backend.app.core.config import settings
from .client import ModelProvider
from .functions import DECOMPOSER_FUNCTION, COPYWRITER_FUNCTION
from .schemas import DecomposerResult, CopywriterResult
from .prompts import PromptManager


class LLMService:
    """Service for LLM-powered banner generation pipeline.

    Provides decomposition of user prompts and copywriting generation
    using GigaChat with structured output via function calling.
    """

    def __init__(self):
        """Initializes the service with model provider and prompt manager."""
        self._provider = ModelProvider()
        self._prompts = PromptManager()

    async def decompose(
        self,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> DecomposerResult:
        """Decomposes user prompt into image and text components.

        Uses fixed session_id to cache system prompt across requests.

        Args:
            user_prompt: Raw user request for banner generation.
            temperature: Sampling temperature (lower = more precise).
            max_tokens: Maximum tokens for input + output.

        Returns:
            DecomposerResult: Structured decomposition with image_prompt,
                image_negative, and text_prompt.

        Raises:
            ValueError: If model does not return expected function call.
        """
        messages = [
            {"role": "system", "content": self._prompts.get_decomposer_prompt()},
            {"role": "user", "content": user_prompt},
        ]

        raw = await self._provider.generate_structured(
            messages=messages,
            function=DECOMPOSER_FUNCTION,
            session_id=settings.DECOMPOSER_SESSION_ID,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return DecomposerResult(**raw)

    async def copywrite(
        self,
        text_prompt: str,
        session_id: str,
        history: list[dict] | None = None,
        temperature: float = 0.8,
        max_tokens: int = 1024,
    ) -> tuple[CopywriterResult, list[dict]]:
        """Generates advertising copy for banner.

        Args:
            text_prompt: Product/service information or follow-up request.
            session_id: User session ID from backend.
            history: Previous messages or None for first request.
            temperature: Sampling temperature (higher = more creative).
            max_tokens: Maximum tokens for input + output.

        Returns:
            Tuple of (CopywriterResult, updated messages history).

        Raises:
            ValueError: If model does not return expected function call.
        """
        if history is None:
            messages = [
                {"role": "system", "content": self._prompts.get_copywriter_prompt()},
            ]
        else:
            messages = history.copy()
        messages.append({"role": "user", "content": text_prompt})

        raw = await self._provider.generate_structured(
            messages=messages,
            function=COPYWRITER_FUNCTION,
            session_id=session_id,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        messages.append(
            {"role": "assistant", "content": json.dumps(raw, ensure_ascii=False)}
        )

        return CopywriterResult(**raw), messages
