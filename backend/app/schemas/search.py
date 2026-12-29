
import uuid

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=20)
    document_ids: list[uuid.UUID] | None = None
    search_type: str = Field(
        default="semantic",
        pattern="^(semantic|keyword|hybrid)$",
    )


class SearchResult(BaseModel):
    document_id: uuid.UUID
    chunk_index: int
    content: str
    distance: float
    
