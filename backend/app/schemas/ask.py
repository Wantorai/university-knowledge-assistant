from pydantic import BaseModel, Field

from app.schemas.search import SearchResult


class AskRequest(BaseModel):
    query: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=20)
    document_ids: list[str] | None = None
    search_type: str = Field(
        default="semantic",
        pattern="^(semantic|hybrid)$",
    )


class AskResponse(BaseModel):
    answer: str
    sources: list[SearchResult]