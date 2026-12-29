import uuid
from unittest.mock import Mock

import pytest
from sqlalchemy.orm import Session

from app.api import search as search_api
from app.schemas.search import SearchRequest


@pytest.mark.parametrize(
    "document_ids",
    [
        None,
        [],
        [
            uuid.UUID("11111111-1111-1111-1111-111111111111"),
            uuid.UUID("22222222-2222-2222-2222-222222222222"),
        ],
    ],
)
def test_search_endpoint_passes_document_ids_to_semantic_search(
    monkeypatch, document_ids
) -> None:
    db = Mock(spec=Session)
    search_mock = Mock(return_value=[])
    monkeypatch.setattr(search_api, "search_similar_chunks", search_mock)
    request = SearchRequest(query="test query", document_ids=document_ids)

    result = search_api.search_documents(request, db)

    assert result == []
    search_mock.assert_called_once_with(
        db=db,
        query="test query",
        limit=5,
        document_ids=document_ids,
    )
