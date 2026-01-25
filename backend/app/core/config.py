from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

APP_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables or configured by default values.

    Attributes:
        YANDEX_API_KEY: API key for Yandex Cloud.
        YANDEX_FOLDER_ID: Yandex Cloud folder ID.
        YANDEX_BASE_URL: Base URL for Yandex GPT API.
        YANDEX_MODEL: Model name to use.
        LOGS_DIR: Path to directory for log files.
        WORKFLOW_TEMPLATES_DIR: Path to directory with ComfyUI workflow templates.
        GENERATED_WORKFLOWS_DIR: Path to directory for generated workflows.
        OUTPUT_IMAGES_DIR: Path to directory where ComfyUI saves output images.
        BASE_IMAGES_DIR: Path to directory with base images for generation.
        COMFYUI_SERVER: ComfyUI host:port address.
        FONTS_FOLDER: Path to directory with fonts for layout service.
        REDIS_URL: URL for Redis connection.
    """

    YANDEX_API_KEY: str = Field(description="API key for Yandex Cloud", default="")
    YANDEX_FOLDER_ID: str = Field(description="Yandex Cloud folder ID", default="")
    YANDEX_BASE_URL: str = Field(default="https://llm.api.cloud.yandex.net/v1")
    YANDEX_MODEL: str = Field(default="yandexgpt/rc")

    LOGS_DIR: Path = Field(default=Path("logs"))

    WORKFLOW_TEMPLATES_DIR: Path = Field(default=Path("workflows/comfy/templates"))
    GENERATED_WORKFLOWS_DIR: Path = Field(default=Path("workflows/comfy/generated"))

    OUTPUT_IMAGES_DIR: Path = Field(default=Path("/data/output"))
    BASE_IMAGES_DIR: Path = Field(default=Path("/data/base_images"))
    COMFYUI_SERVER: str = Field(default="127.0.0.1:8188")
    FONTS_FOLDER: Path = Field(default=Path("fonts/"))
    REDIS_URL: str = Field(default="redis://redis:6379/0")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
