import fitz
import pytest
from docx import Document

from app.services.document_extraction import (
    DocumentExtractionError,
    UnsupportedDocumentFormatError,
    extract_text,
)


def test_extracts_text_from_all_pdf_pages_in_order(tmp_path) -> None:
    path = tmp_path / "notes.pdf"
    pdf = fitz.open()
    for text in ("First page", "Second page"):
        page = pdf.new_page()
        page.insert_text((72, 72), text)
    pdf.save(path)
    pdf.close()

    assert extract_text(path) == "First page\nSecond page"


def test_extracts_nonempty_docx_paragraphs_in_order(tmp_path) -> None:
    path = tmp_path / "notes.docx"
    document = Document()
    document.add_paragraph("First paragraph")
    document.add_paragraph("")
    document.add_paragraph("Second paragraph")
    document.save(path)

    assert extract_text(path) == "First paragraph\nSecond paragraph"


def test_rejects_unsupported_file_extension(tmp_path) -> None:
    path = tmp_path / "notes.txt"
    path.write_text("plain text", encoding="utf-8")

    with pytest.raises(UnsupportedDocumentFormatError, match="Expected .pdf or .docx"):
        extract_text(path)


def test_reports_invalid_document(tmp_path) -> None:
    path = tmp_path / "invalid.pdf"
    path.write_bytes(b"not a valid PDF")

    with pytest.raises(DocumentExtractionError, match="Could not read document"):
        extract_text(path)
