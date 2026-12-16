import uuid

from app.core.celery_app import celery_app
from app.db.session import SessionLocal
from app.services.document_service import get_document_by_id, update_document_status
from app.services.document_chunk_service import (
    create_document_chunks,
    delete_document_chunks,
    generate_chunk_embeddings,
)
from app.services.document_extraction import extract_text
from app.services.chunking import chunk_text
from app.services.file_storage import PROJECT_ROOT

@celery_app.task
def test_task(name: str) -> str:
    return f"Hello, {name}! Celery is working."


@celery_app.task
def process_document(document_id: str) -> str:
    try:
        document_uuid = uuid.UUID(document_id)
    except ValueError:
        raise ValueError(f"Invalid document ID: {document_id}")

    db = SessionLocal()

    try:
        document = get_document_by_id(db, document_uuid)

        if document is None:
            return f"Document {document_id} not found."

        if not document.storage_path:
            raise ValueError("Document storage path is missing.")

        update_document_status(db, document_uuid, "processing")

        file_path = PROJECT_ROOT / document.storage_path

        text = extract_text(file_path)

        if not text.strip():
            raise ValueError("No text could be extracted from the document.")

        chunks = chunk_text(text)

        delete_document_chunks(db, document_uuid)
        create_document_chunks(db, document_uuid, chunks)
        generate_chunk_embeddings(db, document_uuid)

        update_document_status(db, document_uuid, "processed")

        return f"Document {document_id} processed. Created {len(chunks)} chunks."

    except Exception:
        db.rollback()

        try:
            update_document_status(db, document_uuid, "failed")
        except Exception:
            db.rollback()

        raise

    finally:
        db.close()
