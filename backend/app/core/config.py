from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    GIGACHAT_CREDENTIALS: str = Field(description="Authentication key for GigaChat API")
    GIGACHAT_SCOPE: str = Field(default="GIGACHAT_API_PERS")
    GIGACHAT_MODEL: str = Field(default="GigaChat-2-Pro")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
