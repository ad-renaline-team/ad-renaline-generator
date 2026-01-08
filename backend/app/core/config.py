from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

APP_ROOT = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    GIGACHAT_CREDENTIALS: str = Field(description="Authentication key for GigaChat API")
    GIGACHAT_SCOPE: str = Field(default="GIGACHAT_API_PERS")
    GIGACHAT_MODEL: str = Field(default="GigaChat-2-Pro")
    GIGACHAT_MODELS_ORDER: list[str] = Field(default=["GigaChat-2-Max", "GigaChat-2-Pro", "GigaChat-2"])
    GIGACHAT_AUTH_URL: str = Field(default="https://ngw.devices.sberbank.ru:9443/api/v2/oauth")
    GIGACHAT_BASE_URL: str = Field(default="https://gigachat.devices.sberbank.ru/api/v1")

    DECOMPOSER_SESSION_ID: str = Field(default="decomposer")

    RUSSIAN_CERT_PATH: str = Field(default=str(APP_ROOT / "certs" / "russian_trusted_root_ca_pem.crt"))

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
