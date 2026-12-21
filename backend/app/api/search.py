
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.documents import get_db
from app.schemas.search import SearchRequest, SearchResult
from app.services.document_chunk_service import search_similar_chunks


router = APIRouter(prefix="/search", tags=["search"])


@router.post("", response_model=list[SearchResult])
def search_documents(
    request: SearchRequest,
    db: Session = Depends(get_db),
):
    results = search_similar_chunks(
        db=db,
        query=request.query,
        limit=request.limit,
        document_id=request.document_id,
    )

    return [
        SearchResult(
            document_id=chunk.document_id,
            chunk_index=chunk.chunk_index,
            content=chunk.content,
            distance=distance,
        )
        for chunk, distance in results
    ]
