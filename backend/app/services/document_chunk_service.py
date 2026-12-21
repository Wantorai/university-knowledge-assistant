
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document_chunk import DocumentChunk

from app.services.embedding_service import get_embedding


def create_document_chunks(
    db: Session,
    document_id: uuid.UUID,
    chunks: list[str],
) -> list[DocumentChunk]:
    document_chunks = [
        DocumentChunk(
            document_id=document_id,
            chunk_index=index,
            content=content,
        )
        for index, content in enumerate(chunks)
    ]

    db.add_all(document_chunks)
    db.commit()

    for chunk in document_chunks:
        db.refresh(chunk)

    return document_chunks


def get_document_chunks(
    db: Session,
    document_id: uuid.UUID,
) -> list[DocumentChunk]:
    statement = (
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
    )

    result = db.execute(statement)
    return list(result.scalars().all())


def delete_document_chunks(
    db: Session,
    document_id: uuid.UUID,
) -> int:
    chunks = get_document_chunks(db, document_id)

    if not chunks:
        return 0

    for chunk in chunks:
        db.delete(chunk)

    db.commit()

    return len(chunks)


def generate_chunk_embeddings(
    db: Session,
    document_id: uuid.UUID,
) -> int:
    chunks = get_document_chunks(db, document_id)

    if not chunks:
        return 0

    try:
        for chunk in chunks:
            chunk.embedding = get_embedding(chunk.content)

        db.commit()

    except Exception:
        db.rollback()
        raise

    return len(chunks)




def search_similar_chunks(
    db: Session,
    query: str,
    limit: int = 5,
    document_id: uuid.UUID | None = None,
) -> list[tuple[DocumentChunk, float]]:
    query_embedding = get_embedding(query)

    distance = DocumentChunk.embedding.cosine_distance(query_embedding)

    statement = (
        select(DocumentChunk, distance.label("distance"))
        .where(DocumentChunk.embedding.is_not(None))
    )

    if document_id is not None:
        statement = statement.where(
            DocumentChunk.document_id == document_id
        )

    statement = (
        statement
        .order_by(distance)
        .limit(limit)
    )

    result = db.execute(statement)

    return [
        (chunk, distance)
        for chunk, distance in result.all()
    ]
