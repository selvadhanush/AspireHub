import io
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from app.dependencies import get_vector_store_repo, require_groq_api_key
from app.exceptions import DocumentProcessingError, LLMCallError
from app.repositories.vector_store import VectorStoreRepository
from app.schemas.learning import AskRequest, AskResponse, DocumentInfo, UploadResponse
from app.services.llm import chat

router = APIRouter()


@router.post("/ask", response_model=AskResponse)
async def ask_question(
    request: AskRequest,
    repo: VectorStoreRepository = Depends(get_vector_store_repo),
    _: str = Depends(require_groq_api_key),
):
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

    return AskResponse(response=content, sources=sources)


@router.get("/documents", response_model=list[DocumentInfo])
async def list_documents(repo: VectorStoreRepository = Depends(get_vector_store_repo)):
    return repo.list_documents()


@router.post("/upload", response_model=UploadResponse)
async def upload_pdf(
    file: UploadFile = File(...),
    repo: VectorStoreRepository = Depends(get_vector_store_repo),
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
