
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.document import Document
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
    document_ids: list[uuid.UUID] | None = None,
) -> list[tuple[DocumentChunk, float]]:
    query_embedding = get_embedding(query)

    distance = DocumentChunk.embedding.cosine_distance(query_embedding)

    statement = (
        select(DocumentChunk, distance.label("distance"))
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(Document.status == "processed")
        .where(DocumentChunk.embedding.is_not(None))
    )

    if document_ids:
        statement = statement.where(
            DocumentChunk.document_id.in_(document_ids)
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



def search_keyword_chunks(
    db: Session,
    query: str,
    limit: int = 5,
    document_ids: list[uuid.UUID] | None = None,
) -> list[tuple[DocumentChunk, float]]:
    search_vector = func.to_tsvector("english", DocumentChunk.content)

    search_query = func.to_tsquery(
        "english",
        " | ".join(query.split()),
    )

    rank = func.ts_rank(search_vector, search_query)

    statement = (
        select(DocumentChunk, rank.label("rank"))
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(Document.status == "processed")
        .where(search_vector.bool_op("@@")(search_query))
    )

    if document_ids:
        statement = statement.where(
            DocumentChunk.document_id.in_(document_ids)
        )

    statement = statement.order_by(rank.desc()).limit(limit)

    result = db.execute(statement)

    return [(chunk, score) for chunk, score in result.all()]



def hybrid_search_chunks(
    db: Session,
    query: str,
    limit: int = 5,
    document_ids: list[uuid.UUID] | None = None,
) -> list[tuple[DocumentChunk, float]]:
    candidate_limit = max(limit * 5, 25)

    semantic_results = search_similar_chunks(
        db=db,
        query=query,
        limit=candidate_limit,
        document_ids=document_ids,
    )

    keyword_results = search_keyword_chunks(
        db=db,
        query=query,
        limit=candidate_limit,
        document_ids=document_ids,
    )

    scores: dict[uuid.UUID, float] = {}
    chunks: dict[uuid.UUID, DocumentChunk] = {}

    k = 60

    for results in (semantic_results, keyword_results):
        for rank, (chunk, _) in enumerate(results, start=1):
            chunk_id = chunk.id

            chunks[chunk_id] = chunk
            scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (k + rank)

    ranked_chunks = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True,
    )

    return [
        (chunks[chunk_id], score)
        for chunk_id, score in ranked_chunks[:limit]
    ]
