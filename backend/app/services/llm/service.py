from .client import ModelProvider
from .prompts import PromptManager
from .schemas import CopywriterResult, DecomposerResult


class LLMService:
    """Service for LLM-powered banner generation pipeline.

    Provides decomposition of user prompts and copywriting generation
    using YandexGPT with content-based structured output.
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
