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

    def add_documents(self, chunks: list[str], metadatas: list[dict]) -> None:
        """Store chunks with per-chunk metadata (document_id/filename/page_number),
        so retrieval can later scope by document and attribute answers to sources.
        """
        self._store.add_texts(texts=chunks, metadatas=metadatas)

    def similarity_search(self, query: str, k: int = 3, document_ids: list[str] | None = None) -> list[dict]:
        """Returns retrieved chunks with their metadata attached, instead of the
        previous bare page_content strings (which discarded Document.metadata).
        """
        where = {"document_id": {"$in": document_ids}} if document_ids else None
        results = self._store.similarity_search(query, k=k, filter=where)
        return [
            {
                "content": doc.page_content,
                "filename": doc.metadata.get("filename", "unknown"),
                "page_number": doc.metadata.get("page_number"),
                "document_id": doc.metadata.get("document_id"),
            }
            for doc in results
        ]

    def retrieve_context(
        self, query: str, k: int = 3, document_ids: list[str] | None = None
    ) -> tuple[str, list[dict]]:
        """Returns (joined_text, sources) from a single retrieval call, so callers
        get both the context to feed the LLM and the citations to show the user
        without querying twice. sources is de-duplicated by (filename, page_number).
        """
        try:
            chunks = self.similarity_search(query, k=k, document_ids=document_ids)
        except Exception:
            # Fallback if the collection doesn't exist yet or is empty.
            return "", []

        context = "\n\n".join(chunk["content"] for chunk in chunks)

        seen = set()
        sources = []
        for chunk in chunks:
            key = (chunk["filename"], chunk["page_number"])
            if key not in seen:
                seen.add(key)
                sources.append({"filename": chunk["filename"], "page_number": chunk["page_number"]})

        return context, sources

    def list_documents(self) -> list[dict]:
        """Stopgap document listing for GET /documents, querying Chroma's own
        stored metadata directly (dedup by document_id). Superseded by a real
        SQL-backed Document table query once feature/accounts-and-chat-history
        lands its own persistence layer.
        """
        raw = self._store._collection.get(include=["metadatas"])
        seen = {}
        for metadata in raw.get("metadatas", []):
            doc_id = metadata.get("document_id")
            if doc_id and doc_id not in seen:
                seen[doc_id] = {"document_id": doc_id, "filename": metadata.get("filename", "unknown")}
        return list(seen.values())
