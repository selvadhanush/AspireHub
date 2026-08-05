from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

from app.config import CHROMA_PERSIST_DIR, EMBEDDING_MODEL


class VectorStoreRepository:
    """Owns all Chroma vector-store access so routers/services never touch
    langchain_chroma.Chroma directly. One instance holds one embedding model
    and one Chroma handle, meant to be constructed once (see
    app.dependencies.get_vector_store_repo) rather than per-request.
    """

    def __init__(
        self,
        persist_directory: str = CHROMA_PERSIST_DIR,
        embedding_model: str = EMBEDDING_MODEL,
    ):
        self._embeddings = HuggingFaceEmbeddings(model_name=embedding_model)
        self._store = Chroma(
            persist_directory=persist_directory,
            embedding_function=self._embeddings,
        )

    def add_texts(self, texts: list[str]) -> None:
        self._store.add_texts(texts)

    def similarity_search(self, query: str, k: int = 3) -> list[str]:
        results = self._store.similarity_search(query, k=k)
        return [doc.page_content for doc in results]

    def retrieve_context(self, query: str, k: int = 3) -> str:
        try:
            chunks = self.similarity_search(query, k=k)
            return "\n\n".join(chunks)
        except Exception:
            # Fallback if the collection doesn't exist yet or is empty.
            return ""
