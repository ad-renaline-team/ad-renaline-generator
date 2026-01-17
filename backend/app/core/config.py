from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

APP_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    GIGACHAT_CREDENTIALS: str = Field(description="Authentication key for GigaChat API", default="")
    GIGACHAT_SCOPE: str = Field(default="GIGACHAT_API_PERS")
    GIGACHAT_MODEL: str = Field(default="GigaChat-2-Pro")
    GIGACHAT_MODELS_ORDER: list[str] = Field(default=["GigaChat-2-Max", "GigaChat-2-Pro", "GigaChat-2"])
    GIGACHAT_AUTH_URL: str = Field(default="https://ngw.devices.sberbank.ru:9443/api/v2/oauth")
    GIGACHAT_BASE_URL: str = Field(default="https://gigachat.devices.sberbank.ru/api/v1")

    DECOMPOSER_SESSION_ID: str = Field(default="decomposer")

    RUSSIAN_CERT_PATH: str = Field(default=str(APP_ROOT / "certs" / "russian_trusted_root_ca_pem.crt"))

    LOGS_DIR: Path = Field(default=Path("logs"))

    WORKFLOW_TEMPLATES_DIR: Path = Field(default=Path("workflows/comfy/templates"))
    GENERATED_WORKFLOWS_DIR: Path = Field(default=Path("workflows/comfy/generated"))

    # Directory where ComfyUI saves output images (mounted/accessible to backend)
    OUTPUT_IMAGES_DIR: Path = Field(default=Path("/data/output"))
    REDIS_URL: str = Field(default="redis://redis:6379/0")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
