import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document


def get_documents(db: Session) -> list[Document]:
    statement = select(Document).order_by(Document.created_at.desc())
    result = db.execute(statement)
    return list(result.scalars().all())


def create_document(db: Session, filename: str, 
                    file_type: str, storage_path: str | None = None,) -> Document:
    document = Document(filename=filename, file_type=file_type, storage_path=storage_path,)
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def get_document_by_id(db: Session, document_id: uuid.UUID) -> Document | None:
    statement = select(Document).where(Document.id == document_id)
    result = db.execute(statement)
    return result.scalar_one_or_none()


def delete_document(db: Session, document_id: uuid.UUID) -> bool:
    statement = select(Document).where(Document.id == document_id)
    document = db.execute(statement).scalar_one_or_none()
    if document is None:
        return False

    db.delete(document)
    db.commit()
    return True


def update_document_status(
    db: Session, document_id: uuid.UUID, status: str
) -> Document | None:
    statement = select(Document).where(Document.id == document_id)
    document = db.execute(statement).scalar_one_or_none()
    if document is None:
        return None

    document.status = status
    db.commit()
    db.refresh(document)
    return document
