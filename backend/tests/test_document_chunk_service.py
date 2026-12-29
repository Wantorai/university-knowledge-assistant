
import uuid
from unittest.mock import Mock

import pytest
from sqlalchemy.orm import Session

from app.models.document import Document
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



def test_generate_chunk_embeddings(db, monkeypatch):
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

    embedding = [0.1] * 768
    embedding_calls = []

    def mock_get_embedding(text):
        embedding_calls.append(text)
        return embedding

    monkeypatch.setattr(
        document_chunk_service,
        "get_document_chunks",
        lambda db, document_id: chunks,
    )
    monkeypatch.setattr(
        document_chunk_service,
        "get_embedding",
        mock_get_embedding,
    )

    result = document_chunk_service.generate_chunk_embeddings(
        db, document_id
    )

    assert result == 2
    assert embedding_calls == ["First chunk", "Second chunk"]

    for chunk in chunks:
        assert chunk.embedding == embedding

    db.commit.assert_called_once()
    db.rollback.assert_not_called()



def test_generate_chunk_embeddings_rolls_back_on_error(db, monkeypatch):
    document_id = uuid.uuid4()
    chunks = [
        DocumentChunk(
            document_id=document_id,
            chunk_index=0,
            content="First chunk",
        ),
    ]

    monkeypatch.setattr(
        document_chunk_service,
        "get_document_chunks",
        lambda db, document_id: chunks,
    )
    monkeypatch.setattr(
        document_chunk_service,
        "get_embedding",
        Mock(side_effect=RuntimeError("Ollama error")),
    )

    with pytest.raises(RuntimeError, match="Ollama error"):
        document_chunk_service.generate_chunk_embeddings(db, document_id)

    db.rollback.assert_called_once()
    db.commit.assert_not_called()



def test_generate_chunk_embeddings_when_empty(db, monkeypatch):
    monkeypatch.setattr(
        document_chunk_service,
        "get_document_chunks",
        lambda db, document_id: [],
    )

    get_embedding_mock = Mock()
    monkeypatch.setattr(
        document_chunk_service,
        "get_embedding",
        get_embedding_mock,
    )

    result = document_chunk_service.generate_chunk_embeddings(
        db, uuid.uuid4()
    )

    assert result == 0
    get_embedding_mock.assert_not_called()
    db.commit.assert_not_called()
    db.rollback.assert_not_called()



def test_search_similar_chunks(db, monkeypatch):
    expected_chunks = [
        DocumentChunk(
            document_id=uuid.uuid4(),
            chunk_index=0,
            content="AI helps employees automate repetitive tasks.",
            embedding=[0.1] * 768,
        ),
        DocumentChunk(
            document_id=uuid.uuid4(),
            chunk_index=1,
            content="AI improves workplace productivity.",
            embedding=[0.2] * 768,
        ),
    ]

    query_embedding = [0.3] * 768

    get_embedding_mock = Mock(return_value=query_embedding)
    monkeypatch.setattr(
        document_chunk_service,
        "get_embedding",
        get_embedding_mock,
    )

    db.execute.return_value.all.return_value = [
        (expected_chunks[0], 0.15),
        (expected_chunks[1], 0.25),
    ]

    result = document_chunk_service.search_similar_chunks(
        db,
        "How does AI help employees?",
    )

    assert result == [
        (expected_chunks[0], 0.15),
        (expected_chunks[1], 0.25),
    ]
    db.execute.assert_called_once()



def test_search_similar_chunks_when_empty(db, monkeypatch):
    monkeypatch.setattr(
        document_chunk_service,
        "get_embedding",
        Mock(return_value=[0.1] * 768),
    )

    db.execute.return_value.all.return_value = []

    result = document_chunk_service.search_similar_chunks(
        db,
        "How does AI help employees?",
    )

    assert result == []
    db.execute.assert_called_once()



def test_search_similar_chunks_with_custom_limit(db, monkeypatch):
    monkeypatch.setattr(
        document_chunk_service,
        "get_embedding",
        Mock(return_value=[0.1] * 768),
    )

    db.execute.return_value.all.return_value = []

    document_chunk_service.search_similar_chunks(
        db,
        "How does AI help employees?",
        limit=3,
    )

    db.execute.assert_called_once()

    statement = db.execute.call_args.args[0]

    assert statement._limit_clause.value == 3                    




def test_search_similar_chunks_with_multiple_document_ids(db, monkeypatch):
    document_ids = [uuid.uuid4(), uuid.uuid4()]

    monkeypatch.setattr(
        document_chunk_service,
        "get_embedding",
        Mock(return_value=[0.1] * 768),
    )

    db.execute.return_value.all.return_value = []

    document_chunk_service.search_similar_chunks(
        db,
        "How does AI help employees?",
        document_ids=document_ids,
    )

    db.execute.assert_called_once()

    statement = db.execute.call_args.args[0]
    where_conditions = statement.whereclause.clauses

    assert any(
        condition.compare(DocumentChunk.document_id.in_(document_ids))
        for condition in where_conditions
    )




@pytest.mark.parametrize("document_ids", [None, []])
def test_search_similar_chunks_without_document_filter(db, monkeypatch, document_ids):
    monkeypatch.setattr(
        document_chunk_service,
        "get_embedding",
        Mock(return_value=[0.1] * 768),
    )

    db.execute.return_value.all.return_value = []

    document_chunk_service.search_similar_chunks(
        db,
        "How does AI help employees?",
        document_ids=document_ids,
    )

    db.execute.assert_called_once()

    statement = db.execute.call_args.args[0]

    where_conditions = statement.whereclause.clauses
    assert any(
        condition.compare(Document.status == "processed")
        for condition in where_conditions
    )
    assert any(
        condition.compare(DocumentChunk.embedding.is_not(None))
        for condition in where_conditions
    )
    assert len(where_conditions) == 2


def test_search_keyword_chunks_filters_multiple_document_ids(db, monkeypatch):
    document_ids = [uuid.uuid4(), uuid.uuid4()]
    db.execute.return_value.all.return_value = []

    result = document_chunk_service.search_keyword_chunks(
        db,
        "university assistant",
        document_ids=document_ids,
    )

    assert result == []
    db.execute.assert_called_once()
    statement = db.execute.call_args.args[0]
    where_conditions = statement.whereclause.clauses
    assert any(
        condition.compare(DocumentChunk.document_id.in_(document_ids))
        for condition in where_conditions
    )
    assert any(
        condition.compare(Document.status == "processed")
        for condition in where_conditions
    )


@pytest.mark.parametrize("document_ids", [None, []])
def test_search_keyword_chunks_without_document_filter(db, document_ids):
    db.execute.return_value.all.return_value = []

    result = document_chunk_service.search_keyword_chunks(
        db,
        "university assistant",
        document_ids=document_ids,
    )

    assert result == []
    statement = db.execute.call_args.args[0]
    assert len(statement.whereclause.clauses) == 2
    assert any(
        condition.compare(Document.status == "processed")
        for condition in statement.whereclause.clauses
    )


def test_hybrid_search_passes_document_ids_to_both_searches(db, monkeypatch):
    document_ids = [uuid.uuid4(), uuid.uuid4()]
    semantic_search = Mock(return_value=[])
    keyword_search = Mock(return_value=[])
    monkeypatch.setattr(
        document_chunk_service, "search_similar_chunks", semantic_search
    )
    monkeypatch.setattr(
        document_chunk_service, "search_keyword_chunks", keyword_search
    )

    result = document_chunk_service.hybrid_search_chunks(
        db,
        "university assistant",
        limit=5,
        document_ids=document_ids,
    )

    assert result == []
    semantic_search.assert_called_once_with(
        db=db,
        query="university assistant",
        limit=10,
        document_ids=document_ids,
    )
    keyword_search.assert_called_once_with(
        db=db,
        query="university assistant",
        limit=10,
        document_ids=document_ids,
    )
