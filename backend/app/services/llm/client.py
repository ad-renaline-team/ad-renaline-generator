from openai import AsyncOpenAI
from openai import (
    AuthenticationError,
    RateLimitError,
    APITimeoutError,
    APIConnectionError,
    APIStatusError,
    InternalServerError,
    PermissionDeniedError,
    NotFoundError,
)
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential_jitter,
    retry_if_exception,
)
from typing import List, Dict, Any, Optional
from app.core.config import settings


class TokenManager:
    """Token manager for GigaChat API authentication.

    Provides caching and automatic token refresh.

    Attributes:
        _credentials: Base64-encoded credentials.
        _scope: Token scope.
        _auth_url: URL for token retrieval.
        _access_token: Cached access token.
        _expires_at: Token expiration timestamp.
        _lock: Async lock for thread-safe token refresh.
    """

    def __init__(self, credentials: str, scope: str, auth_url: str):
        """Initializes the token manager.

        Args:
            credentials: Base64-encoded credentials.
            scope: Token scope.
            auth_url: URL for token retrieval.
        """
        self._credentials = credentials
        self._scope = scope
        self._auth_url = auth_url
        self._access_token: Optional[str] = None
        self._expires_at: float = 0
        self._lock = asyncio.Lock()

    async def _fetch_new_token(self) -> str:
        """Fetches a new token from the authorization server.

        Returns:
            str: New access token.

        Raises:
            httpx.HTTPStatusError: On HTTP request error.
        """
        payload = {"scope": self._scope}
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": f"Basic {self._credentials}",
            "RqUID": str(uuid.uuid4()),
        }

        async with httpx.AsyncClient(verify=settings.RUSSIAN_CERT_PATH) as client:
            response = await client.post(self._auth_url, headers=headers, data=payload)
            response.raise_for_status()

            data = response.json()
            self._access_token = data["access_token"]
            self._expires_at = data["expires_at"] / 1000

            return self._access_token

    async def get_token(self) -> str:
        """Gets a valid token with automatic refresh.

        Returns cached token if still valid, otherwise requests
        a new one using a lock for thread safety.

from backend.app.core.config import settings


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
