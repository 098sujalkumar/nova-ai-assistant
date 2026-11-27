from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from app.config import settings
from app.services.llm_provider import get_embeddings
from app.services.document_processor import delete_document as remove_from_registry
from app.services.document_processor import list_documents, load_registry
from app.services.hybrid_search import HybridRetriever, ScoredDocument


class VectorStoreService:
    def __init__(self):
        Path(settings.chroma_persist_dir).mkdir(parents=True, exist_ok=True)
        self._embeddings: Embeddings | None = None
        self._vectorstore: Chroma | None = None
        self._all_documents: list[Document] = []
        self._hybrid: HybridRetriever | None = None

    def _get_embeddings(self) -> Embeddings:
        if self._embeddings is None:
            self._embeddings = get_embeddings()
        return self._embeddings

    def _get_vectorstore(self) -> Chroma:
        if self._vectorstore is None:
            self._vectorstore = Chroma(
                collection_name="research_docs",
                embedding_function=self._get_embeddings(),
                persist_directory=settings.chroma_persist_dir,
            )
            self._refresh_documents_cache()
        return self._vectorstore

    def _refresh_documents_cache(self) -> None:
        store = self._vectorstore
        if store is None:
            return
        data = store.get(include=["documents", "metadatas"])
        docs: list[Document] = []
        for content, metadata in zip(data.get("documents", []), data.get("metadatas", [])):
            if content:
                docs.append(Document(page_content=content, metadata=metadata or {}))
        self._all_documents = docs
        retriever = store.as_retriever(search_kwargs={"k": settings.retrieval_k * 2})
        self._hybrid = HybridRetriever(
            documents=docs,
            vector_retriever=retriever,
            vector_weight=settings.hybrid_vector_weight,
            bm25_weight=settings.hybrid_bm25_weight,
            k=settings.retrieval_k,
        )

    def add_documents(self, chunks: list[Document]) -> None:
        store = self._get_vectorstore()
        store.add_documents(chunks)
        self._refresh_documents_cache()

    def search(
        self,
        query: str,
        document_ids: list[str] | None = None,
    ) -> list[ScoredDocument]:
        store = self._get_vectorstore()
        if self._hybrid is None:
            self._refresh_documents_cache()

        assert self._hybrid is not None
        results = self._hybrid.search(query)

        if document_ids:
            allowed = set(document_ids)
            results = [
                hit
                for hit in results
                if hit.document.metadata.get("document_id") in allowed
            ]

        return results[: settings.retrieval_k]

    def delete_document(self, document_id: str) -> bool:
        store = self._get_vectorstore()
        data = store.get(where={"document_id": document_id}, include=["metadatas"])
        ids = data.get("ids", [])
        if ids:
            store.delete(ids=ids)
        removed = remove_from_registry(document_id)
        self._refresh_documents_cache()
        return removed

    def documents_count(self) -> int:
        registry = load_registry()
        return len(registry.get("documents", {}))

    def list_documents(self) -> list[dict]:
        return list_documents()


vector_store = VectorStoreService()
