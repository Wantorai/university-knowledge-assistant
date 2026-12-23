
import httpx
import time

from app.core.config import settings


def generate_answer(query: str, context: str) -> str:

    print("GENERATE_ANSWER STARTED")

    url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/chat"

    prompt = (
        "Answer directly using only the provided context. "
        "Do not include reasoning or explanations of your thought process. "
        "If the context does not contain the answer, say that "
        "there is not enough information.\n\n"
        f"Context:\n{context}\n\n"
        f"Question:\n{query}"
    )

    payload = {
        "model": settings.OLLAMA_GENERATION_MODEL,
        "messages": [
            {
                "role": "user",
                "content": prompt,
            }
        ],
        "think": False,
        "stream": False,
        "options": {
            "num_predict": 512
        },
    }

    print(f"Context length: {len(context)} characters")

    start_time = time.perf_counter()

    response = httpx.post(url, json=payload, timeout=180.0)

    elapsed = time.perf_counter() - start_time
    print(f"Ollama generation took {elapsed:.2f} seconds")

    response.raise_for_status()

    data = response.json()

    print("Ollama done reason:", data.get("done_reason"))

    answer = data.get("message", {}).get("content", "").strip()

    # Remove the reasoning block if Qwen3 includes it.
    if "</think>" in answer:
        answer = answer.rsplit("</think>", 1)[1].strip()
    elif "<think>" in answer:
        raise ValueError("Ollama returned an incomplete thinking block.")

    if not answer:
        raise ValueError("Ollama returned an empty answer.")

    return answer
