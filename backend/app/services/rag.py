from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

from app.config import CHROMA_PERSIST_DIR, EMBEDDING_MODEL


def get_vectorstore():
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    return Chroma(persist_directory=CHROMA_PERSIST_DIR, embedding_function=embeddings)


def retrieve_context(prompt: str, k: int = 3) -> str:
    try:
        vectorstore = get_vectorstore()
        results = vectorstore.similarity_search(prompt, k=k)
        return "\n\n".join([doc.page_content for doc in results])
    except Exception:
        # Fallback if DB doesn't exist yet or is empty
        return ""
