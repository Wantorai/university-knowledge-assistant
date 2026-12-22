from pydantic import BaseModel, Field

from app.schemas.search import SearchResult


class AskRequest(BaseModel):
    query: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=20)
    document_id: str | None = None


class AskResponse(BaseModel):
    answer: str
    sources: list[SearchResult]