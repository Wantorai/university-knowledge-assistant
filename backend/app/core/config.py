from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_EMBEDDINGS_ENDPOINT: str = "/api/embeddings"
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"
    OLLAMA_EMBEDDING_DIMENSION: int = Field(default=768, gt=0)
    OLLAMA_TIMEOUT: float = Field(default=30, gt=0)
    OLLAMA_GENERATION_ENDPOINT: str = "/api/generate"
    OLLAMA_GENERATION_MODEL: str = "qwen3:4b-instruct-2507-q4_K_M"
    POSTGRES_DB: str = "university_assistant"
    POSTGRES_USER: str = "university_user"
    POSTGRES_PASSWORD: SecretStr = SecretStr("")
    POSTGRES_PORT: int = Field(default=5433, ge=1, le=65535)
    REDIS_PASSWORD: SecretStr = Field(default=SecretStr(""))
    REDIS_PORT: int = Field(default=6379, ge=1, le=65535)

    @property
    def DATABASE_URL(self) -> URL:
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD.get_secret_value(),
            host="localhost",
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
        )


settings = Settings()
