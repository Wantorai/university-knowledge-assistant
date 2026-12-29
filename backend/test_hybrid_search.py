import uuid

from app.db.session import SessionLocal
from app.services.document_chunk_service import hybrid_search_chunks

from app.services.document_chunk_service import (
    search_similar_chunks,
    search_keyword_chunks,
)

document_id = uuid.UUID(
    "010d6fc0-bdc6-4be3-99e0-22b7099312bf"
)

db = SessionLocal()

try:
    # results = hybrid_search_chunks(
    #     db=db,
    #     query="Which technologies and tools are listed in this resume?",
    #     limit=10,
    #     document_ids=[document_id],
    # )

    semantic_results = search_similar_chunks(
        db=db,
        query="Which technologies and tools are listed in this resume?",
        limit=10,
        document_ids=[document_id],
    )

    keyword_results = search_keyword_chunks(
        db=db,
        query="Which technologies and tools are listed in this resume?",
        limit=10,
        document_ids=[document_id],
    )

    print("\n=== SEMANTIC SEARCH ===")
    for i, (chunk, score) in enumerate(semantic_results, 1):
        print(f"Rank: {i}, Chunk: {chunk.chunk_index}, Distance: {score:.4f}")

    print("\n=== KEYWORD SEARCH ===")
    for i, (chunk, score) in enumerate(keyword_results, 1):
        print(f"Rank: {i}, Chunk: {chunk.chunk_index}, Score: {score:.4f}")

    # for chunk, score in results:
    #     print(f"\nChunk: {chunk.chunk_index}")
    #     print(f"RRF score: {score}")
    #     print(chunk.content[:500])

finally:
    db.close()


