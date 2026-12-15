from pathlib import Path
from typing import cast

import fitz
from docx import Document


class UnsupportedDocumentFormatError(ValueError):
    """Raised when a document has an unsupported file extension."""


class DocumentExtractionError(Exception):
    """Raised when a supported document cannot be read or parsed."""


def extract_text(file_path: str | Path) -> str:
    """Extract text from a PDF or DOCX file at ``file_path``."""
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix not in {".pdf", ".docx"}:
        raise UnsupportedDocumentFormatError(
            f"Unsupported document format '{path.suffix}'. Expected .pdf or .docx."
        )

    try:
        if suffix == ".pdf":
            with fitz.open(path) as pdf:
                page_texts = (cast(str, page.get_text("text")).strip() for page in pdf)
                return "\n".join(page_texts)

        document = Document(str(path))
        return "\n".join(paragraph.text for paragraph in document.paragraphs if paragraph.text.strip())
    except Exception as exc:
        raise DocumentExtractionError(f"Could not read document '{path}'.") from exc
