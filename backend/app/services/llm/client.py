from backend.app.core.config import settings

from gigachat import context
from gigachat import GigaChat
from gigachat.models import Chat, Messages, ChatCompletion

class ModelProvider:
    def __init__(self):
        self.client = GigaChat(
            credentials=settings.GIGACHAT_CREDENTIALS,
            scope=settings.GIGACHAT_SCOPE,
            model=settings.GIGACHAT_MODEL,
            verify_ssl_certs=False
        )

    async def generate(self,
                    messages: list[Messages],
                    session_id: str,
                    temperature: float,
                    top_p: float,
                    repetition_penalty: float,
                    max_tokens: int) -> ChatCompletion:
        """
            Построение запроса, настройка кэширования токенов
            и генерация ответа GigaChat API.
        """

        payload = Chat(
            messages=messages,
            temperature=temperature,
            top_p=top_p,
            repetition_penalty=repetition_penalty,
            max_tokens=max_tokens,
        )
        token = context.session_id_cvar.set(session_id)

        try:
            response = await self.client.achat(payload)
            return response
        finally:
            context.session_id_cvar.reset(token)
