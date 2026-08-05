from sqlalchemy.orm import Session

from app.exceptions import NotFoundError
from app.models.document import Document


def create(db: Session, document_id: str, user_id: int, filename: str) -> Document:
    doc = Document(document_id=document_id, user_id=user_id, filename=filename)
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def list_for_user(db: Session, user_id: int) -> list[Document]:
    return db.query(Document).filter(Document.user_id == user_id).all()


def get_owned(db: Session, user_id: int, document_id: str) -> Document:
    """Validates that `document_id` (as passed into /ask or /copilot/design)
    actually belongs to `user_id`. Without this check, Chroma's own `where`
    filter has no per-user concept -- User B could pass User A's document_id
    and retrieve A's content, since only this table knows who owns what.
    Raises NotFoundError (not a distinct "forbidden") on any mismatch so a
    non-owner can't tell "doesn't exist" from "not yours".
    """
    doc = (
        db.query(Document)
        .filter(Document.document_id == document_id, Document.user_id == user_id)
        .first()
    )
    if doc is None:
        raise NotFoundError(f"Document {document_id} not found.")
    return doc
