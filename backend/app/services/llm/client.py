import asyncio
import httpx
import time
import uuid
from openai import AsyncOpenAI
from typing import List, Dict, Any, Optional
from backend.app.core.config import settings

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

        Returns:
            str: Valid access token.
        """
        if self._access_token and time.time() < (self._expires_at - 60):
            return self._access_token

        async with self._lock:
            if self._access_token and time.time() < (self._expires_at - 60):
                return self._access_token

            return await self._fetch_new_token()

class ModelProvider:
    """Provider for interacting with GigaChat API.

    Uses OpenAI SDK for sending requests.

    Attributes:
        _base_url: GigaChat API base URL.
        _model: Model name to use.
        _auth: Token manager instance.
    """

    def __init__(self):
        """Initializes the provider with configuration settings."""
        self._base_url = settings.GIGACHAT_BASE_URL
        self._model = settings.GIGACHAT_MODEL
        self._auth = TokenManager(
            credentials=settings.GIGACHAT_CREDENTIALS,
            scope=settings.GIGACHAT_SCOPE,
            auth_url=settings.GIGACHAT_AUTH_URL
        )

    async def generate(
        self,
        messages: List[Dict[str, Any]],
        session_id: str,
        temperature: float,
        top_p: float,
        max_tokens: int
    ) -> Any:
        """Builds request and generates model response.

        Args:
            messages: List of message dictionaries for the conversation.
            session_id: Unique session identifier.
            temperature: Sampling temperature for generation.
            top_p: Nucleus sampling probability.
            max_tokens: Maximum number of tokens to generate.

        Returns:
            Any: Chat completion response from the model.
        """

        token = await self._auth.get_token()
        http_client = httpx.AsyncClient(verify=str(settings.RUSSIAN_CERT_PATH))

        client = AsyncOpenAI(
            api_key=token,
            base_url=self._base_url,
            http_client=http_client
        )

        try:
            response = await client.chat.completions.create(
                model=self._model,
                messages=messages,
                temperature=temperature,
                top_p=top_p,
                max_tokens=max_tokens,
                extra_headers={"X-Session-ID": session_id}
            )

            return response
        finally:
            await http_client.aclose()
