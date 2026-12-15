
from pathlib import Path

from app.services import file_storage


def test_save_file_creates_file(tmp_path, monkeypatch):
    upload_dir = tmp_path / "storage" / "uploads"
    monkeypatch.setattr(file_storage, "UPLOAD_DIR", upload_dir)
    monkeypatch.setattr(file_storage, "PROJECT_ROOT", tmp_path)

    content = b"test file content"

    result = file_storage.save_file(content, "lecture.pdf")

    saved_path = tmp_path / result

    assert saved_path.exists()
    assert saved_path.read_bytes() == content
    assert saved_path.suffix == ".pdf"


def test_save_file_generates_unique_names(tmp_path, monkeypatch):
    upload_dir = tmp_path / "storage" / "uploads"
    monkeypatch.setattr(file_storage, "UPLOAD_DIR", upload_dir)
    monkeypatch.setattr(file_storage, "PROJECT_ROOT", tmp_path)

    first_path = file_storage.save_file(b"first", "lecture.pdf")
    second_path = file_storage.save_file(b"second", "lecture.pdf")

    assert first_path != second_path
    assert (tmp_path / first_path).read_bytes() == b"first"
    assert (tmp_path / second_path).read_bytes() == b"second"


def test_save_file_creates_upload_directory(tmp_path, monkeypatch):
    upload_dir = tmp_path / "storage" / "uploads"
    monkeypatch.setattr(file_storage, "UPLOAD_DIR", upload_dir)
    monkeypatch.setattr(file_storage, "PROJECT_ROOT", tmp_path)

    file_storage.save_file(b"content", "document.docx")

    assert upload_dir.exists()
    assert upload_dir.is_dir()
