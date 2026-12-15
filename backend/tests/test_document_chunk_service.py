
import uuid
from unittest.mock import Mock

import pytest
from sqlalchemy.orm import Session

from app.models.document_chunk import DocumentChunk
from app.services import document_chunk_service


@pytest.fixture
def db():
    return Mock(spec=Session)


def test_create_document_chunks(db):
    document_id = uuid.uuid4()
    contents = ["First chunk", "Second chunk", "Third chunk"]

    result = document_chunk_service.create_document_chunks(
        db, document_id, contents
    )

    assert len(result) == 3

    for index, chunk in enumerate(result):
        assert isinstance(chunk, DocumentChunk)
        assert chunk.document_id == document_id
        assert chunk.chunk_index == index
        assert chunk.content == contents[index]

    db.add_all.assert_called_once_with(result)
    db.commit.assert_called_once()
    assert db.refresh.call_count == 3


def test_get_document_chunks(db):
    document_id = uuid.uuid4()
    expected_chunks = [
        DocumentChunk(
            document_id=document_id,
            chunk_index=0,
            content="First chunk",
        ),
        DocumentChunk(
            document_id=document_id,
            chunk_index=1,
            content="Second chunk",
        ),
    ]

    db.execute.return_value.scalars.return_value.all.return_value = (
        expected_chunks
    )

    result = document_chunk_service.get_document_chunks(db, document_id)

    assert result == expected_chunks
    db.execute.assert_called_once()


def test_delete_document_chunks(db, monkeypatch):
    document_id = uuid.uuid4()
    chunks = [
        DocumentChunk(
            document_id=document_id,
            chunk_index=0,
            content="First chunk",
        ),
        DocumentChunk(
            document_id=document_id,
            chunk_index=1,
            content="Second chunk",
        ),
    ]

    monkeypatch.setattr(
        document_chunk_service,
        "get_document_chunks",
        lambda db, document_id: chunks,
    )

    result = document_chunk_service.delete_document_chunks(db, document_id)

    assert result == 2
    assert db.delete.call_count == 2
    db.commit.assert_called_once()


def test_delete_document_chunks_when_empty(db, monkeypatch):
    monkeypatch.setattr(
        document_chunk_service,
        "get_document_chunks",
        lambda db, document_id: [],
    )

    result = document_chunk_service.delete_document_chunks(db, uuid.uuid4())

    assert result == 0
    db.delete.assert_not_called()
    db.commit.assert_not_called()
