import httpx

from app.core.config import settings


class EmbeddingServiceError(Exception):
    """Raised when Ollama cannot provide a valid embedding."""


def get_embedding(text: str) -> list[float]:
    """Return an embedding for text from the local Ollama service."""
    if not text.strip():
        raise ValueError("text must not be empty.")

    url = (
        f"{settings.OLLAMA_BASE_URL.rstrip('/')}/"
        f"{settings.OLLAMA_EMBEDDINGS_ENDPOINT.lstrip('/')}"
    )

    try:
        response = httpx.post(
            url,
            json={"model": settings.OLLAMA_EMBEDDING_MODEL, "prompt": text},
            timeout=settings.OLLAMA_TIMEOUT,
        )
        response.raise_for_status()
        payload = response.json()
    except httpx.HTTPError as exc:
        raise EmbeddingServiceError(
            "Could not connect to Ollama or the Ollama request failed."
        ) from exc
    except ValueError as exc:
        raise EmbeddingServiceError("Ollama returned an invalid JSON response.") from exc

    if not isinstance(payload, dict):
        raise EmbeddingServiceError("Ollama returned an invalid response format.")
    if "error" in payload:
        raise EmbeddingServiceError(f"Ollama error: {payload['error']}")

    embedding = payload.get("embedding")
    if not isinstance(embedding, list) or not embedding:
        raise EmbeddingServiceError("Ollama response must contain a non-empty embedding list.")
    if not all(
        isinstance(value, (int, float)) and not isinstance(value, bool)
        for value in embedding
    ):
        raise EmbeddingServiceError("Ollama embedding must contain only numbers.")
    if len(embedding) != settings.OLLAMA_EMBEDDING_DIMENSION:
        raise EmbeddingServiceError(
            "Ollama embedding has an unexpected dimension: "
            f"expected {settings.OLLAMA_EMBEDDING_DIMENSION}, got {len(embedding)}."
        )

    return embedding
