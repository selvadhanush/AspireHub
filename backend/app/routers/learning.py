import io

from fastapi import APIRouter, File, HTTPException, UploadFile
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import BaseModel
from pypdf import PdfReader

from app.config import CHROMA_PERSIST_DIR, EMBEDDING_MODEL, GROQ_API_KEY
from app.services.llm import chat
from app.services.rag import retrieve_context

router = APIRouter()


class AskRequest(BaseModel):
    prompt: str


@router.post("/ask")
async def ask_question(request: AskRequest):
    if not GROQ_API_KEY:
        raise HTTPException(status_code=500, detail="GROQ_API_KEY is not configured.")

    try:
        context = retrieve_context(request.prompt, k=3)

        if context:
            system_prompt = (
                "You are a helpful AI assistant. Answer the user's question based ONLY on the following context. "
                "If the answer is not in the context, say 'I don't have enough information to answer that based on the uploaded documents.'\n\n"
                "Context:\n" + context
            )
        else:
            system_prompt = "You are a helpful AI assistant."

        content = await chat(system_prompt, [{"role": "user", "content": request.prompt}])
        return {"response": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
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

        # 2. Split Text into Chunks
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )
        chunks = text_splitter.split_text(clean_text)

        # 3. Generate Embeddings & Store in Vector DB (ChromaDB)
        embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
        Chroma.from_texts(
            texts=chunks,
            embedding=embeddings,
            persist_directory=CHROMA_PERSIST_DIR,
        )

        return {
            "message": "Data stored in vector DB",
            "filename": file.filename,
            "chunks_created": len(chunks),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process PDF: {str(e)}")
