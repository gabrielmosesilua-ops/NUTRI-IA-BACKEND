from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application configuration.

    Every value has a sane local-dev default but is meant to be overridden
    via environment variables / the .env file in real deployments.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- App ---
    APP_NAME: str = "Nutri AI API"
    APP_ENV: str = "development"  # development | staging | production
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = True

    # --- Database ---
    DATABASE_URL: str = (
        "postgresql+asyncpg://nutriai:nutriai_dev_pw@localhost:5432/nutriai_db"
    )

    # --- Security / JWT ---
    JWT_SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION_super_secret_key"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # --- CORS ---
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://localhost:5184",
        "capacitor://localhost",
        "http://localhost",
    ]

    # --- Redis (used from Fase 6 onward: cache / rate limit / celery broker) ---
    REDIS_URL: str = "redis://localhost:6379/0"

    # --- IA local via Ollama (chat + visão) ---
    # OLLAMA_BASE_URL: http://localhost:11434 se o Ollama roda no host;
    # http://ollama:11434 se roda como serviço no docker-compose (padrão).
    OLLAMA_BASE_URL: str = "http://ollama:11434"
    OLLAMA_CHAT_MODEL: str = "llama3.2"
    OLLAMA_VISION_MODEL: str = "llama3.2-vision"
    OLLAMA_REQUEST_TIMEOUT_SECONDS: int = 120

    # --- File storage (Fase 4: fotos de refeições) ---
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 8


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
