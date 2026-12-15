import httpx
import pytest

from app.core.config import settings
from app.services.embedding_service import (
    EmbeddingServiceError,
    get_embedding,
)


def _configure_settings(monkeypatch) -> str:
    monkeypatch.setattr(settings, "OLLAMA_BASE_URL", "http://ollama-test:11434/")
    monkeypatch.setattr(settings, "OLLAMA_EMBEDDINGS_ENDPOINT", "//api/embeddings")
    monkeypatch.setattr(settings, "OLLAMA_EMBEDDING_MODEL", "test-embedding-model")
    monkeypatch.setattr(settings, "OLLAMA_EMBEDDING_DIMENSION", 3)
    monkeypatch.setattr(settings, "OLLAMA_TIMEOUT", 12.5)
    return "http://ollama-test:11434/api/embeddings"


def test_get_embedding_posts_text_using_configured_settings(monkeypatch) -> None:
    url = _configure_settings(monkeypatch)
    embedding = [0.1, -0.2, 0.3]
    request_details = {}

    def mock_post(url, *, json, timeout):
        request_details.update(url=url, json=json, timeout=timeout)
        request = httpx.Request("POST", url)
        return httpx.Response(200, json={"embedding": embedding}, request=request)

    monkeypatch.setattr(httpx, "post", mock_post)

    assert get_embedding("test input") == embedding
    assert request_details == {
        "url": url,
        "json": {"model": "test-embedding-model", "prompt": "test input"},
        "timeout": 12.5,
    }


@pytest.mark.parametrize("text", ["", " \t\n"])
def test_get_embedding_rejects_empty_text(text: str) -> None:
    with pytest.raises(ValueError, match="text must not be empty"):
        get_embedding(text)


def test_get_embedding_reports_connection_failure(monkeypatch) -> None:
    url = _configure_settings(monkeypatch)
    request = httpx.Request("POST", url)

    def mock_post(*args, **kwargs):
        raise httpx.ConnectError("connection refused", request=request)

    monkeypatch.setattr(httpx, "post", mock_post)

    with pytest.raises(EmbeddingServiceError, match="Could not connect to Ollama"):
        get_embedding("test input")


def test_get_embedding_reports_http_error(monkeypatch) -> None:
    url = _configure_settings(monkeypatch)
    request = httpx.Request("POST", url)

    def mock_post(*args, **kwargs):
        return httpx.Response(500, request=request)

    monkeypatch.setattr(httpx, "post", mock_post)

    with pytest.raises(EmbeddingServiceError, match="Ollama request failed"):
        get_embedding("test input")


def test_get_embedding_reports_ollama_error_payload(monkeypatch) -> None:
    _configure_settings(monkeypatch)

    def mock_post(url, *, json, timeout):
        request = httpx.Request("POST", url)
        return httpx.Response(200, json={"error": "model unavailable"}, request=request)

    monkeypatch.setattr(httpx, "post", mock_post)

    with pytest.raises(EmbeddingServiceError, match="model unavailable"):
        get_embedding("test input")


@pytest.mark.parametrize(
    "embedding",
    [[], [0.1, 0.2], [0.1, "invalid", 0.3], [0.1, True, 0.3]],
)
def test_get_embedding_rejects_empty_invalid_or_wrong_dimension_embedding(
    monkeypatch, embedding
) -> None:
    _configure_settings(monkeypatch)

    def mock_post(url, *, json, timeout):
        request = httpx.Request("POST", url)
        return httpx.Response(200, json={"embedding": embedding}, request=request)

    monkeypatch.setattr(httpx, "post", mock_post)

    with pytest.raises(EmbeddingServiceError):
        get_embedding("test input")
