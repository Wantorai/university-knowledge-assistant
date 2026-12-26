
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.schemas.document import DocumentResponse
from app.services.document_service import create_document
from app.services.file_storage import save_file, delete_file
from app.tasks.document_tasks import process_document

from typing import cast
from celery import Task
import uuid


from app.services.document_service import (
    create_document,
    update_document_status,
    get_documents,
    get_document_by_id,
    delete_document,
)

router = APIRouter(prefix="/documents", tags=["documents"])

MAX_FILE_SIZE = 20 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".pdf": "pdf",
    ".docx": "docx",
}


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("", response_model=list[DocumentResponse])
def list_documents(db: Session = Depends(get_db)):
    return get_documents(db)



@router.delete("/{document_id}")
def remove_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    document = get_document_by_id(db, document_id)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    if document.status == "processing":
        raise HTTPException(
            status_code=409,
            detail="Cannot delete a document while it is being processed.",
        )

    storage_path = document.storage_path

    if storage_path:
        delete_file(storage_path)

    delete_document(db, document_id)

    return {"message": "Document deleted successfully."}




@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required.",
        )

    extension = (
        "." + file.filename.rsplit(".", 1)[-1].lower()
        if "." in file.filename
        else ""
    )

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported.",
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 20 MB limit.",
        )

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    storage_path = save_file(content, file.filename)

    try:
        document = create_document(
            db=db,
            filename=file.filename,
            file_type=ALLOWED_EXTENSIONS[extension],
            storage_path=storage_path,
        )

    except Exception:
        db.rollback()
        delete_file(storage_path)
        raise

    try:
        cast(Task, process_document).delay(str(document.id))

    except Exception as exc:
        try:
            update_document_status(db, document.id, "failed")
        except Exception:
            db.rollback()

        raise HTTPException(
            status_code=503,
            detail=(
                "Document was uploaded, but background processing "
                "could not be started."
            ),
        ) from exc

    return document
