
import uuid

from sentence_transformers import CrossEncoder

from app.db.session import SessionLocal
from app.services.document_chunk_service import hybrid_search_chunks


QUERY = "List the technologies, frameworks, programming languages, libraries, and development tools that the candidate has actually used in their work experience."

DOCUMENT_ID = uuid.UUID(
    "010d6fc0-bdc6-4be3-99e0-22b7099312bf"
)

db = SessionLocal()

try:
    # 1. Retrieve candidate chunks using our existing hybrid search.
    results = hybrid_search_chunks(
        db=db,
        query=QUERY,
        limit=10,
        document_ids=[DOCUMENT_ID],
    )

    # 2. Load the reranking model.
    model = CrossEncoder(
        "BAAI/bge-reranker-base"
    )

    # # 3. Prepare question-document pairs.
    # pairs = [
    #     (QUERY, chunk.content)
    #     for chunk, _ in results
    # ]

    selected_chunks = [
        chunk
        for chunk, _ in results
        if chunk.chunk_index in [8, 14, 17]
    ]

    pairs = [
        (QUERY, chunk.content)
        for chunk in selected_chunks
    ]

    # 4. Calculate relevance scores.
    scores = model.predict(pairs)

    # 5. Sort chunks by reranker score.
    reranked_results = sorted(
        zip(results, scores),
        key=lambda item: float(item[1]),
        reverse=True,
    )

    print("\n=== RERANKED RESULTS ===")

    # for (chunk, _), score in reranked_results:
    for (chunk, score) in sorted(
        zip(selected_chunks, scores),
        key=lambda item: float(item[1]),
        reverse=True,
                        ):    
        print(f"\nChunk: {chunk.chunk_index}")
        print(f"Reranker score: {float(score):.4f}")
        print("_" * 50)
        print(chunk.content[:700])

finally:
    db.close()
