import io

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from app.dependencies import get_vector_store_repo, require_groq_api_key
from app.exceptions import DocumentProcessingError, LLMCallError
from app.repositories.vector_store import VectorStoreRepository
from app.schemas.learning import AskRequest, UploadResponse
from app.services.llm import chat

router = APIRouter()


@router.post("/ask")
async def ask_question(
    request: AskRequest,
    repo: VectorStoreRepository = Depends(get_vector_store_repo),
    _: str = Depends(require_groq_api_key),
):
    context = repo.retrieve_context(request.prompt, k=3)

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

    return {"response": content}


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
        extracted_text = ""
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                extracted_text += text + "\n"

        # Clean the text (remove excessive newlines/spaces)
        clean_text = " ".join(extracted_text.split())

        if not clean_text:
            raise HTTPException(status_code=400, detail="Could not extract text from the PDF.")

        # Split text into chunks
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )
        chunks = text_splitter.split_text(clean_text)

        # Generate embeddings & store in the vector DB (ChromaDB)
        repo.add_texts(chunks)

        return UploadResponse(
            message="Data stored in vector DB",
            filename=file.filename,
            chunks_created=len(chunks),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise DocumentProcessingError(f"Failed to process PDF: {str(e)}")
