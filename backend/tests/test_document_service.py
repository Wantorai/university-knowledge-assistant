import uuid
from unittest.mock import Mock, call

from sqlalchemy.orm import Session

from app.models.document import Document
from app.services.document_service import (
    create_document,
    delete_document,
    get_document_by_id,
    update_document_status,
)


def test_create_document_adds_commits_refreshes_and_returns_document() -> None:
    db = Mock(spec=Session)

    result = create_document(db, filename="lecture.pdf", file_type="pdf")

    assert isinstance(result, Document)
    assert result.filename == "lecture.pdf"
    assert result.file_type == "pdf"
    assert db.mock_calls == [
        call.add(result),
        call.commit(),
        call.refresh(result),
    ]


def test_get_document_by_id_returns_found_document() -> None:
    document_id = uuid.uuid4()
    document = Document(filename="lecture.pdf", file_type="pdf")
    db = Mock(spec=Session)
    db.execute.return_value.scalar_one_or_none.return_value = document

    result = get_document_by_id(db, document_id)

    assert result is document
    db.execute.assert_called_once()
    db.execute.return_value.scalar_one_or_none.assert_called_once_with()
    statement = db.execute.call_args.args[0]
    assert statement.whereclause.right.value == document_id


def test_get_document_by_id_returns_none_when_not_found() -> None:
    document_id = uuid.uuid4()
    db = Mock(spec=Session)
    db.execute.return_value.scalar_one_or_none.return_value = None

    result = get_document_by_id(db, document_id)

    assert result is None
    db.execute.assert_called_once()
    db.execute.return_value.scalar_one_or_none.assert_called_once_with()
    statement = db.execute.call_args.args[0]
    assert statement.whereclause.right.value == document_id


def test_delete_document_deletes_and_commits_when_found() -> None:
    document_id = uuid.uuid4()
    document = Document(filename="lecture.pdf", file_type="pdf")
    db = Mock(spec=Session)
    db.execute.return_value.scalar_one_or_none.return_value = document

    result = delete_document(db, document_id)

    assert result is True
    db.execute.assert_called_once()
    db.delete.assert_called_once_with(document)
    db.commit.assert_called_once_with()


def test_delete_document_does_not_delete_or_commit_when_not_found() -> None:
    document_id = uuid.uuid4()
    db = Mock(spec=Session)
    db.execute.return_value.scalar_one_or_none.return_value = None

    result = delete_document(db, document_id)

    assert result is False
    db.execute.assert_called_once()
    db.delete.assert_not_called()
    db.commit.assert_not_called()


def test_update_document_status_updates_and_returns_document() -> None:
    document_id = uuid.uuid4()
    document = Document(filename="lecture.pdf", file_type="pdf")
    db = Mock(spec=Session)
    db.execute.return_value.scalar_one_or_none.return_value = document

    result = update_document_status(db, document_id, "processed")

    assert document.status == "processed"
    assert result is document
    db.commit.assert_called_once_with()
    db.refresh.assert_called_once_with(document)


def test_update_document_status_returns_none_when_not_found() -> None:
    document_id = uuid.uuid4()
    db = Mock(spec=Session)
    db.execute.return_value.scalar_one_or_none.return_value = None

    result = update_document_status(db, document_id, "processed")

    assert result is None
    db.commit.assert_not_called()
    db.refresh.assert_not_called()
