from pydantic import ValidationError
import pytest

from app.core.config import Settings


SETTING_ENV_NAMES = (
    "OLLAMA_BASE_URL",
    "OLLAMA_EMBEDDINGS_ENDPOINT",
    "OLLAMA_EMBEDDING_MODEL",
    "OLLAMA_EMBEDDING_DIMENSION",
    "OLLAMA_TIMEOUT",
)


def _clear_setting_environment(monkeypatch) -> None:
    for name in SETTING_ENV_NAMES:
        monkeypatch.delenv(name, raising=False)


def test_settings_use_defaults_without_loading_user_env(monkeypatch) -> None:
    _clear_setting_environment(monkeypatch)

    settings = Settings(_env_file=None)

    assert settings.OLLAMA_BASE_URL == "http://localhost:11434"
    assert settings.OLLAMA_EMBEDDINGS_ENDPOINT == "/api/embeddings"
    assert settings.OLLAMA_EMBEDDING_MODEL == "nomic-embed-text"
    assert settings.OLLAMA_EMBEDDING_DIMENSION == 768
    assert settings.OLLAMA_TIMEOUT == 30


def test_environment_variables_override_defaults(monkeypatch) -> None:
    _clear_setting_environment(monkeypatch)
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://ollama-test:11434")
    monkeypatch.setenv("OLLAMA_EMBEDDING_MODEL", "test-embedding-model")
    monkeypatch.setenv("OLLAMA_EMBEDDING_DIMENSION", "1024")

    settings = Settings(_env_file=None)

    assert settings.OLLAMA_BASE_URL == "http://ollama-test:11434"
    assert settings.OLLAMA_EMBEDDING_MODEL == "test-embedding-model"
    assert settings.OLLAMA_EMBEDDING_DIMENSION == 1024


def test_extra_dotenv_variables_are_ignored(tmp_path, monkeypatch) -> None:
    _clear_setting_environment(monkeypatch)
    env_file = tmp_path / ".env"
    env_file.write_text(
        "OLLAMA_EMBEDDING_MODEL=test-model\nUNRELATED_SETTING=ignored\n",
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert settings.OLLAMA_EMBEDDING_MODEL == "test-model"


def test_embedding_dimension_must_be_positive(monkeypatch) -> None:
    _clear_setting_environment(monkeypatch)
    monkeypatch.setenv("OLLAMA_EMBEDDING_DIMENSION", "0")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)
