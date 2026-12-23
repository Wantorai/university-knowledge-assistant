
import httpx
import time

from app.core.config import settings


def generate_answer(query: str, context: str) -> str:

    print("GENERATE_ANSWER STARTED")

    url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/chat"



    prompt = (
        "/no_think\n"
        "Answer the question using only the provided context.\n"
        "For questions containing multiple parts, evaluate each part independently.\n"
        "IMPORTANT: Do not say that information is missing if the context "
        "contains a relevant fact that partially answers the question.\n"
        "Include all relevant facts explicitly stated in the context.\n"
        "If a requested detail is missing, explain exactly which detail is missing "
        "without discarding the information that is available.\n"
        "Do not assume facts or invent missing details.\n"
        "Do not include reasoning or explanations of your thought process.\n\n"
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
            "num_predict": 256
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

    answer = answer.strip()

    return answer
