import io
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db, get_vector_store_repo, require_groq_api_key
from app.exceptions import DocumentProcessingError, LLMCallError
from app.models.user import User
from app.repositories import document_repo
from app.repositories.vector_store import VectorStoreRepository
from app.schemas.learning import AskRequest, AskResponse, DocumentInfo, UploadResponse
from app.services import chat_history
from app.services.llm import chat

router = APIRouter()


@router.post("/ask", response_model=AskResponse)
async def ask_question(
    request: AskRequest,
    repo: VectorStoreRepository = Depends(get_vector_store_repo),
    _: str = Depends(require_groq_api_key),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Each requested document_id must actually belong to the caller -- Chroma's
    # own `where` filter has no per-user concept, so this is the isolation
    # boundary (raises NotFoundError, i.e. 404, on any mismatch).
    if request.document_ids:
        for document_id in request.document_ids:
            document_repo.get_owned(db, current_user.id, document_id)

    context, sources = repo.retrieve_context(request.prompt, k=3, document_ids=request.document_ids)

    if context:
        system_prompt = (
            "You are a helpful AI assistant. Answer the user's question based ONLY on the following context. "
            "If the answer is not in the context, say 'I don't have enough information to answer that based on the uploaded documents.'\n\n"
            "Context:\n" + context
        )
    else:
        system_prompt = "You are a helpful AI assistant."

    try:
        content = await chat(system_prompt, [{"role": "user", "content": request.prompt}])
    except Exception as e:
        raise LLMCallError(str(e))

    session = chat_history.get_or_create_session(db, current_user.id, "learning", request.session_id)
    chat_history.append_message(db, session.id, "user", request.prompt)
    chat_history.append_message(db, session.id, "assistant", content, sources=sources)

    return AskResponse(response=content, sources=sources, session_id=session.id)


@router.get("/documents", response_model=list[DocumentInfo])
async def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = document_repo.list_for_user(db, current_user.id)
    return [DocumentInfo(document_id=d.document_id, filename=d.filename) for d in docs]


@router.post("/upload", response_model=UploadResponse)
async def upload_pdf(
    file: UploadFile = File(...),
    repo: VectorStoreRepository = Depends(get_vector_store_repo),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

    try:
        content = await file.read()
        pdf = PdfReader(io.BytesIO(content))
        document_id = str(uuid.uuid4())

        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )

        # Chunk per page (not concatenate-then-split) so each chunk can carry
        # its own page_number metadata for citations.
        chunks: list[str] = []
        metadatas: list[dict] = []
        for page_number, page in enumerate(pdf.pages, start=1):
            page_text = page.extract_text() or ""
            clean_page_text = " ".join(page_text.split())
            if not clean_page_text:
                continue
            for chunk in text_splitter.split_text(clean_page_text):
                chunks.append(chunk)
                metadatas.append(
                    {"document_id": document_id, "filename": file.filename, "page_number": page_number}
                )

        if not chunks:
            raise HTTPException(status_code=400, detail="Could not extract text from the PDF.")

        # Generate embeddings & store in the vector DB (ChromaDB)
        repo.add_documents(chunks, metadatas)
        document_repo.create(db, document_id=document_id, user_id=current_user.id, filename=file.filename)

        return UploadResponse(
            message="Data stored in vector DB",
            document_id=document_id,
            filename=file.filename,
            chunks_created=len(chunks),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise DocumentProcessingError(f"Failed to process PDF: {str(e)}")
