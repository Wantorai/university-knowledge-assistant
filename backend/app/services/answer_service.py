
import httpx

from app.core.config import settings


def generate_answer(query: str, context: str) -> str:
    url = (
        f"{settings.OLLAMA_BASE_URL}"
        f"{settings.OLLAMA_GENERATION_ENDPOINT}"
    )

    payload = {
        "model": settings.OLLAMA_GENERATION_MODEL,
        "prompt": (
            "Answer the question using only the provided context. "
            "If the context does not contain the answer, say that "
            "there is not enough information.\n\n"
            f"Context:\n{context}\n\n"
            f"Question:\n{query}"
        ),
        "stream": False,
    }

    response = httpx.post(url, json=payload, timeout=120.0)
    response.raise_for_status()

    data = response.json()
    answer = data.get("response", "").strip()

    if not answer:
        raise ValueError("Ollama returned an empty answer.")

    return answer
