# modelbridge-backend/app/core/config.py

from functools import lru_cache
from pathlib import Path
from typing import List, Union

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import AnyHttpUrl, validator


class Settings(BaseSettings):
    """
    Глобальные настройки приложения.
    Читаются из .env или переменных окружения.
    """

    # --- Общие ---
    PROJECT_NAME: str = "ModelBridge API"
    DEBUG: bool = True
    VERSION: str = "1.0.0"

    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # --- Логирование ---
    LOG_LEVEL: str = "INFO"            # DEBUG, INFO, WARNING, ERROR, CRITICAL
    LOG_FORMAT: str = "console"        # console | json

    # --- CORS ---
    CORS_ORIGINS: List[Union[str, AnyHttpUrl]] = ["*"]

    @validator("CORS_ORIGINS", pre=True)
    def assemble_cors(cls, v):
        """
        Позволяет указывать CORS_ORIGINS строкой через запятую в .env
        """
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    # --- База данных ---
    # Пример: postgresql+psycopg://user:pass@host:port/dbname
    DATABASE_URL: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/modelbridge"
    )

    # --- Docker / Registry / MCP ---
    DOCKER_HOST: str = "unix:///var/run/docker.sock"
    REGISTRY_URL: str = "registry.hub.docker.com"

    # --- Auth (пример токена для доступа) ---
    SECRET_KEY: str = "change-me"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # сутки

    # --- Места хранения ---
    BASE_DIR: Path = Path(__file__).resolve().parent.parent

    model_config = SettingsConfigDict(
        env_file=".env",                 # Подхватываем переменные из .env
        env_file_encoding="utf-8",
        case_sensitive=True
    )


@lru_cache()
def get_settings() -> Settings:
    """
    Настройки с кэшированием, чтобы не пересоздавать объект на каждый импорт.
    """
    return Settings()


# Единая точка доступа
settings = get_settings()
