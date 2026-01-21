from typing import Any, Dict, List

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    RateLimitError,
)
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential_jitter,
)

from app.core.config import settings


class ModelProvider:
    """Provider for YandexGPT API using OpenAI SDK.

    Attributes:
        _client: AsyncOpenAI client instance.
        _model: Full model URI for Yandex API.
    """

    def __init__(self):
        """Initializes the provider with configuration settings."""
        self._client = AsyncOpenAI(
            api_key=settings.YANDEX_API_KEY,
            base_url=settings.YANDEX_BASE_URL,
        )
        self._model = f"gpt://{settings.YANDEX_FOLDER_ID}/{settings.YANDEX_MODEL}"

    @staticmethod
    def _retry(exc: BaseException) -> bool:
        """Determines if an exception should trigger a retry.

        Args:
            exc: Exception that was raised.

        Returns:
            True if should retry, False otherwise.
        """
        if isinstance(exc, (RateLimitError, APITimeoutError, APIConnectionError)):
            return True
        if isinstance(exc, APIStatusError) and exc.status_code >= 500:
            return True

        return False

    @retry(
        stop=stop_after_attempt(4),
        wait=wait_exponential_jitter(initial=1, max=30),
        retry=retry_if_exception(_retry.__func__),
        reraise=True,
    )
    async def generate(
        self,
        messages: List[Dict[str, Any]],
        temperature: float = 1.0,
        max_tokens: int = 2000,
    ) -> str:
        """Generates text completion from messages.

        Args:
            messages: List of message dictionaries for the conversation.
            temperature: Sampling temperature for generation.
            max_tokens: Maximum number of tokens to generate.

        Returns:
            Raw content string from model response.

        Raises:
            ValueError: If model returns empty content.
            RateLimitError: On persistent rate limiting.
            APITimeoutError: On persistent timeout.
            APIConnectionError: On persistent connection failure.
            APIStatusError: On server errors.
        """
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        content = response.choices[0].message.content
        if not content:
            raise ValueError("Model returned empty content")

        return content
