import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api.documents import get_db
from app.services import file_storage
from app.api import documents as documents_api


@pytest.fixture
def client():
    db = Mock()

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client, db

    app.dependency_overrides.clear()


def test_upload_document_deletes_file_when_database_fails(
    tmp_path, monkeypatch
):
    upload_dir = tmp_path / "storage" / "uploads"
    monkeypatch.setattr(file_storage, "UPLOAD_DIR", upload_dir)
    monkeypatch.setattr(file_storage, "PROJECT_ROOT", tmp_path)

    db = Mock()
    db.commit.side_effect = Exception("Database error")

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    client = TestClient(app, raise_server_exceptions=False)

    try:
        response = client.post(
            "/documents/upload",
            files={
                "file": (
                    "lecture.pdf",
                    b"test PDF content",
                    "application/pdf",
                )
            },
        )

        assert response.status_code == 500
        assert list(upload_dir.iterdir()) == []
        db.rollback.assert_called_once()

    finally:
        app.dependency_overrides.clear()



def test_upload_document_success(client, tmp_path, monkeypatch):
    test_client, db = client

    upload_dir = tmp_path / "storage" / "uploads"
    monkeypatch.setattr(file_storage, "UPLOAD_DIR", upload_dir)
    monkeypatch.setattr(file_storage, "PROJECT_ROOT", tmp_path)

    expected_document = SimpleNamespace(
        id=uuid.uuid4(),
        filename="lecture.pdf",
        file_type="pdf",
        status="uploaded",
        created_at=datetime.now(timezone.utc),
    )

    create_document_mock = Mock(return_value=expected_document)
    monkeypatch.setattr(
        documents_api, "create_document", create_document_mock
    )

    delay_mock = Mock()
    monkeypatch.setattr(
        documents_api.process_document,
        "delay",
        delay_mock,
    )

    response = test_client.post(
        "/documents/upload",
        files={"file": ("lecture.pdf", b"PDF content", "application/pdf")},
    )

    assert response.status_code == 201
    assert response.json()["filename"] == "lecture.pdf"
    assert response.json()["file_type"] == "pdf"

    saved_files = list(upload_dir.iterdir())
    assert len(saved_files) == 1
    assert saved_files[0].read_bytes() == b"PDF content"

    create_document_mock.assert_called_once()

    delay_mock.assert_called_once_with(str(expected_document.id))



def test_upload_document_rejects_large_file(client):
    test_client, db = client

    content = b"x" * (20 * 1024 * 1024 + 1)

    response = test_client.post(
        "/documents/upload",
        files={"file": ("large.pdf", content, "application/pdf")},
    )

    assert response.status_code == 413
    assert response.json()["detail"] == "File size exceeds the 20 MB limit."
    db.commit.assert_not_called()



def test_upload_document_rejects_unsupported_format(client):
    test_client, db = client

    response = test_client.post(
        "/documents/upload",
        files={"file": ("notes.txt", b"Some text", "text/plain")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Only PDF and DOCX files are supported."
    )
    db.commit.assert_not_called()        



def test_upload_document_returns_503_when_task_enqueue_fails(
    client, monkeypatch
):
    test_client, db = client

    expected_document = SimpleNamespace(
        id=uuid.uuid4(),
        filename="lecture.pdf",
        file_type="pdf",
        status="uploaded",
        created_at=datetime.now(timezone.utc),
    )

    monkeypatch.setattr(
        documents_api,
        "create_document",
        Mock(return_value=expected_document),
    )

    delay_mock = Mock(side_effect=Exception("Redis unavailable"))
    monkeypatch.setattr(
        documents_api.process_document,
        "delay",
        delay_mock,
    )

    update_status_mock = Mock()
    monkeypatch.setattr(
        documents_api,
        "update_document_status",
        update_status_mock,
    )

    response = test_client.post(
        "/documents/upload",
        files={"file": ("lecture.pdf", b"PDF content", "application/pdf")},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Document was uploaded, but background processing could not be started."
    )

    delay_mock.assert_called_once_with(str(expected_document.id))
    update_status_mock.assert_called_once_with(
        db, expected_document.id, "failed"
        )