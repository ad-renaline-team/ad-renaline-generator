import asyncio
import httpx
import time
import uuid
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

    def invalidate_token(self) -> None:
        """Invalidates the current access token to force a refresh on next call."""
        self._access_token = None


class ModelProvider:
    """Provider for interacting with GigaChat API.

    Uses OpenAI SDK for sending requests with automatic retries and model fallback.

    Attributes:
        _base_url: GigaChat API base URL.
        _models_chain: List of models to try in order.
        _auth: Token manager instance.
    """

    def __init__(self):
        """Initializes the provider with configuration settings."""
        models_order = settings.GIGACHAT_MODELS_ORDER
        start_index = models_order.index(settings.GIGACHAT_MODEL)
        self._models_chain = models_order[start_index:]

        self._base_url = settings.GIGACHAT_BASE_URL
        self._auth = TokenManager(
            credentials=settings.GIGACHAT_CREDENTIALS,
            scope=settings.GIGACHAT_SCOPE,
            auth_url=settings.GIGACHAT_AUTH_URL,
        )

    @staticmethod
    def _retry(exc: BaseException) -> bool:
        """Determines if an exception should trigger a retry."""
        if isinstance(exc, (
            AuthenticationError,
            RateLimitError,
            APITimeoutError,
            APIConnectionError,
            InternalServerError,
        )):
            return True

        if isinstance(exc, APIStatusError) and exc.status_code >= 500:
            return True

        return False

    @staticmethod
    def _fallback(exc: BaseException) -> bool:
        """Determines if an exception should trigger model fallback."""
        if isinstance(exc, (
            RateLimitError,
            APITimeoutError,
            APIConnectionError,
            InternalServerError,
            PermissionDeniedError,
            NotFoundError,
        )):
            return True

        if isinstance(exc, APIStatusError) and (exc.status_code == 402 or exc.status_code >= 500):
            return True

        return False

    async def _make_request(
        self,
        model: str,
        messages: List[Dict[str, Any]],
        session_id: str,
        temperature: float,
        top_p: float,
        max_tokens: int,
        max_retries: int,
        function: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """Sends a request to a specific model with retry logic.

        Args:
            model: Model name to use.
            messages: List of message dictionaries for the conversation.
            session_id: Unique session identifier.
            temperature: Sampling temperature for generation.
            top_p: Nucleus sampling probability.
            max_tokens: Maximum number of tokens to generate.
            max_retries: Maximum number of retry attempts.
            function: Optional function definition for structured output.

        Returns:
            Any: Chat completion response from the model.

        Raises:
            APIStatusError: On client errors (400, 402, 403, 413, 422).
            AuthenticationError: On persistent auth failure.
            RateLimitError: On persistent rate limiting.
            APITimeoutError: On persistent timeout.
            APIConnectionError: On persistent connection failure.
        """
        @retry(
            stop=stop_after_attempt(max_retries + 1),
            wait=wait_exponential_jitter(initial=1, max=30),
            retry=retry_if_exception(self._retry),
            reraise=True,
        )
        async def _request() -> Any:
            try:
                token = await self._auth.get_token()

                async with httpx.AsyncClient(
                    verify=str(settings.RUSSIAN_CERT_PATH),
                    timeout=httpx.Timeout(60.0, connect=10.0),
                ) as http_client:
                    client = AsyncOpenAI(
                        api_key=token,
                        base_url=self._base_url,
                        http_client=http_client,
                    )

                    extra_body = None
                    if function:
                        extra_body = {
                            "functions": [function],
                            "function_call": {"name": function["name"]},
                        }

                    return await client.chat.completions.create(
                        model=model,
                        messages=messages,
                        temperature=temperature,
                        top_p=top_p,
                        max_tokens=max_tokens,
                        extra_headers={"X-Session-ID": session_id},
                        extra_body=extra_body,
                    )
            except AuthenticationError:
                self._auth.invalidate_token()
                raise

        return await _request()

    async def generate(
        self,
        messages: List[Dict[str, Any]],
        session_id: str,
        temperature: float = 1.0,
        top_p: float = 1.0,
        max_tokens: int = 8192,
        max_retries: int = 3,
    ) -> Any:
        """Generates model response with automatic fallback to weaker models.

        Tries models in order from strongest to weakest.
        Fallback only on rate limits, server errors (5xx), and network issues.
        Client errors (400, 402, 403, 413, 422) raised immediately.

        Args:
            messages: List of message dictionaries for the conversation.
            session_id: Unique session identifier.
            temperature: Sampling temperature for generation.
            top_p: Nucleus sampling probability.
            max_tokens: Maximum number of tokens to generate.
            max_retries: Maximum number of retry attempts per model.

        Returns:
            Any: Chat completion response from the model.

        Raises:
            APIStatusError: On client errors (400, 402, 403, 413, 422).
            Exception: If all models in chain fail.
        """
        last_exception: Optional[Exception] = None

        for model in self._models_chain:
            try:
                return await self._make_request(
                    model=model,
                    messages=messages,
                    session_id=session_id,
                    temperature=temperature,
                    top_p=top_p,
                    max_tokens=max_tokens,
                    max_retries=max_retries,
                )
            except Exception as e:
                if self._fallback(e):
                    last_exception = e
                    continue
                raise

        raise last_exception

    async def generate_structured(
        self,
        messages: List[Dict[str, Any]],
        function: Dict[str, Any],
        session_id: str,
        temperature: float = 1.0,
        top_p: float = 1.0,
        max_tokens: int = 8192,
        max_retries: int = 3,
    ) -> Dict[str, Any]:
        """Generates structured output using GigaChat function calling.

        Forces model to return data in format defined by function schema.
        Returns parsed arguments dict directly.

        Args:
            messages: List of message dictionaries for the conversation.
            function: Function definition dict with name, description, parameters.
            session_id: Unique session identifier.
            temperature: Sampling temperature for generation.
            top_p: Nucleus sampling probability.
            max_tokens: Maximum number of tokens to generate.
            max_retries: Maximum number of retry attempts per model.

        Returns:
            Dict[str, Any]: Parsed function call arguments.

        Raises:
            ValueError: If model does not return expected function call.
            APIStatusError: On client errors (400, 402, 403, 413, 422).
            Exception: If all models in chain fail.
        """
        last_exception: Optional[Exception] = None

        for model in self._models_chain:
            try:
                response = await self._make_request(
                    model=model,
                    messages=messages,
                    session_id=session_id,
                    temperature=temperature,
                    top_p=top_p,
                    max_tokens=max_tokens,
                    max_retries=max_retries,
                    function=function,
                )

                message = response.choices[0].message

                if not message.function_call:
                    raise ValueError(
                        f"Model did not return function call. "
                        f"Got content: {message.content[:100] if message.content else 'None'}"
                    )

                if message.function_call.name != function["name"]:
                    raise ValueError(
                        f"Wrong function called. "
                        f"Expected: {function['name']}, got: {message.function_call.name}"
                    )

                return message.function_call.arguments

            except ValueError:
                raise
            except Exception as e:
                if self._fallback(e):
                    last_exception = e
                    continue
                raise

        raise last_exception
