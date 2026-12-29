import uuid

from app.db.session import SessionLocal
from app.services.document_chunk_service import search_keyword_chunks

document_id = uuid.UUID(
    "010d6fc0-bdc6-4be3-99e0-22b7099312bf"
)

db = SessionLocal()

try:
    results = search_keyword_chunks(
        db=db,
        query="React Next.js TypeScript Node.js Express PostgreSQL",
        limit=5,
        document_ids=[document_id],
    )

    for chunk, score in results:
        print(f"\nChunk: {chunk.chunk_index}")
        print(f"Rank: {score}")
        print(chunk.content[:500])

finally:
    db.close()
