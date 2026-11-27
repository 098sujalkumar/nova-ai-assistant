from dataclasses import dataclass

from langchain_core.documents import Document
from rank_bm25 import BM25Okapi


@dataclass
class ScoredDocument:
    document: Document
    score: float


class HybridRetriever:
    def __init__(
        self,
        documents: list[Document],
        vector_retriever,
        vector_weight: float = 0.6,
        bm25_weight: float = 0.4,
        k: int = 6,
    ):
        self.documents = documents
        self.vector_retriever = vector_retriever
        self.vector_weight = vector_weight
        self.bm25_weight = bm25_weight
        self.k = k

        tokenized = [self._tokenize(doc.page_content) for doc in documents]
        self.bm25 = BM25Okapi(tokenized) if tokenized else None
        self._doc_key_to_index = {
            self._doc_key(doc): idx for idx, doc in enumerate(documents)
        }

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return text.lower().split()

    @staticmethod
    def _doc_key(doc: Document) -> str:
        meta = doc.metadata
        return f"{meta.get('document_id')}::{meta.get('chunk_index')}"

    def _normalize_scores(self, scores: dict[str, float]) -> dict[str, float]:
        if not scores:
            return {}
        values = list(scores.values())
        min_v, max_v = min(values), max(values)
        if max_v == min_v:
            return {k: 1.0 for k in scores}
        return {k: (v - min_v) / (max_v - min_v) for k, v in scores.items()}

    def _bm25_search(self, query: str, k: int) -> list[ScoredDocument]:
        if not self.bm25 or not self.documents:
            return []

        tokens = self._tokenize(query)
        scores = self.bm25.get_scores(tokens)
        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:k]
        return [
            ScoredDocument(document=self.documents[idx], score=float(score))
            for idx, score in ranked
            if score > 0
        ]

    def _vector_search(self, query: str, k: int) -> list[ScoredDocument]:
        docs = self.vector_retriever.invoke(query)
        if not docs:
            return []
        step = 1.0 / max(len(docs), 1)
        return [
            ScoredDocument(document=doc, score=1.0 - (idx * step))
            for idx, doc in enumerate(docs[:k])
        ]

    def search(self, query: str) -> list[ScoredDocument]:
        vector_hits = self._vector_search(query, self.k * 2)
        bm25_hits = self._bm25_search(query, self.k * 2)

        vector_scores = {
            self._doc_key(hit.document): hit.score for hit in vector_hits
        }
        bm25_scores = {self._doc_key(hit.document): hit.score for hit in bm25_hits}

        norm_vector = self._normalize_scores(vector_scores)
        norm_bm25 = self._normalize_scores(bm25_scores)

        combined_keys = set(norm_vector) | set(norm_bm25)
        combined: list[ScoredDocument] = []

        doc_lookup = {
            self._doc_key(doc): doc for doc in self.documents
        }
        for key in combined_keys:
            score = (
                self.vector_weight * norm_vector.get(key, 0.0)
                + self.bm25_weight * norm_bm25.get(key, 0.0)
            )
            doc = doc_lookup.get(key)
            if doc is not None and score > 0:
                combined.append(ScoredDocument(document=doc, score=score))

        combined.sort(key=lambda x: x.score, reverse=True)
        return combined[: self.k]
