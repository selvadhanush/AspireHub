import asyncio
import io
import json
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse
from groq import AsyncGroq
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app import config
from app.dependencies import (
    get_current_user,
    get_db,
    get_groq_client,
    get_retrieval_cache,
    get_vector_store_repo,
    require_groq_api_key,
)
from app.exceptions import DocumentProcessingError, PayloadTooLargeError
from app.models.user import User
from app.rate_limit import limiter
from app.repositories import document_repo
from app.repositories.vector_store import VectorStoreRepository
from app.schemas.learning import AskRequest, DocumentInfo, UploadResponse
from app.services import chat_history
from app.services.cache import RetrievalCache
from app.services.llm import chat_stream

router = APIRouter()

# Trailing marker in the streamed body that separates answer tokens from a
# JSON-encoded sources list. Frontend's stream reader splits on this.
SOURCES_SENTINEL = "\n\n<<<SOURCES>>>"
ERROR_SENTINEL = "\n\n<<<ERROR>>>"


@router.post("/ask")
@limiter.limit(config.RATE_LIMIT_LLM)
async def ask_question(
    request: Request,
    payload: AskRequest,
    repo: VectorStoreRepository = Depends(get_vector_store_repo),
    groq_client: AsyncGroq = Depends(get_groq_client),
    cache: RetrievalCache = Depends(get_retrieval_cache),
    _: str = Depends(require_groq_api_key),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Each requested document_id must actually belong to the caller -- Chroma's
    # own `where` filter has no per-user concept, so this is the isolation
    # boundary (raises NotFoundError, i.e. 404, on any mismatch).
    if payload.document_ids:
        for document_id in payload.document_ids:
            document_repo.get_owned(db, current_user.id, document_id)

    cached = cache.get(payload.prompt, payload.document_ids)
    if cached is not None:
        context, sources = cached
    else:
        context, sources = repo.retrieve_context(payload.prompt, k=3, document_ids=payload.document_ids)
        cache.set(payload.prompt, payload.document_ids, (context, sources))

    if context:
        system_prompt = (
            "You are a helpful AI assistant. Answer the user's question based ONLY on the following context. "
            "If the answer is not in the context, say 'I don't have enough information to answer that based on the uploaded documents.'\n\n"
            "Context:\n" + context
        )
    else:
        system_prompt = "You are a helpful AI assistant."

    # Created/reused before streaming starts (using the request-scoped `db`)
    # so its id can go in a response header, sent before the body streams.
    session = chat_history.get_or_create_session(db, current_user.id, "learning", payload.session_id)

    async def generate():
        full_text = ""
        try:
            async for token in chat_stream(groq_client, system_prompt, [{"role": "user", "content": payload.prompt}]):
                full_text += token
                yield token
        except Exception as e:
            # Status 200 has already been sent by the time streaming starts,
            # so a mid-stream failure can't become an HTTP 500 -- it surfaces
            # as an in-band error marker instead. Nothing gets persisted.
            yield ERROR_SENTINEL + str(e)
            return

        yield SOURCES_SENTINEL + json.dumps(sources)
        # append_exchange opens its own DB session -- the request-scoped
        # `db` above is torn down by the time this generator runs, since
        # StreamingResponse's body is sent after the endpoint returns.
        await asyncio.to_thread(chat_history.append_exchange, session.id, payload.prompt, full_text, sources)

    return StreamingResponse(
        generate(),
        media_type="text/plain",
        headers={"X-Session-Id": str(session.id)},
    )


@router.get("/documents", response_model=list[DocumentInfo])
async def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = document_repo.list_for_user(db, current_user.id)
    return [DocumentInfo(document_id=d.document_id, filename=d.filename) for d in docs]


@router.post("/upload", response_model=UploadResponse)
@limiter.limit(config.RATE_LIMIT_UPLOAD)
async def upload_pdf(
    request: Request,
    file: UploadFile = File(...),
    repo: VectorStoreRepository = Depends(get_vector_store_repo),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

    max_bytes = config.MAX_UPLOAD_MB * 1024 * 1024

    # Reject oversized uploads without paying for a full read first: trust
    # a client-declared Content-Length when present, and otherwise (or as a
    # backstop against a lying header) read in bounded chunks and bail out
    # the moment the running total crosses the cap instead of buffering the
    # whole body via a single unbounded file.read().
    declared_length = request.headers.get("content-length")
    if declared_length is not None:
        try:
            if int(declared_length) > max_bytes:
                raise PayloadTooLargeError(f"PDF exceeds the {config.MAX_UPLOAD_MB}MB upload limit.")
        except ValueError:
            pass  # malformed header -- fall through to the chunked read guard below

    try:
        read_chunk_size = 1024 * 1024
        byte_chunks: list[bytes] = []
        total = 0
        while True:
            byte_chunk = await file.read(read_chunk_size)
            if not byte_chunk:
                break
            total += len(byte_chunk)
            if total > max_bytes:
                raise PayloadTooLargeError(f"PDF exceeds the {config.MAX_UPLOAD_MB}MB upload limit.")
            byte_chunks.append(byte_chunk)
        content = b"".join(byte_chunks)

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
    except (HTTPException, PayloadTooLargeError):
        raise
    except Exception as e:
        raise DocumentProcessingError(f"Failed to process PDF: {str(e)}")
