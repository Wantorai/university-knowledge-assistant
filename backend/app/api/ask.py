
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.documents import get_db
from app.schemas.ask import AskRequest, AskResponse
from app.schemas.search import SearchResult
from app.services.answer_service import generate_answer
from app.services.document_chunk_service import search_similar_chunks

router = APIRouter(prefix="/ask", tags=["ask"])


@router.post("", response_model=AskResponse)
def ask_question(
    request: AskRequest,
    db: Session = Depends(get_db),
):
    document_id = (
        uuid.UUID(request.document_id)
        if request.document_id is not None
        else None
    )

    results = search_similar_chunks(
        db=db,
        query=request.query,
        limit=request.limit,
        document_id=document_id,
    )

    sources = [
        SearchResult(
            document_id=chunk.document_id,
            chunk_index=chunk.chunk_index,
            content=chunk.content,
            distance=distance,
        )
        for chunk, distance in results
    ]

    context = "\n\n".join(source.content for source in sources)

    answer = generate_answer(
        query=request.query,
        context=context,
    )

    return AskResponse(
        answer=answer,
        sources=sources,
    )
