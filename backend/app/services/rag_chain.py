import json
from collections.abc import AsyncGenerator

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate

from app.config import settings
from app.services.llm_provider import get_chat_model
from app.models.schemas import Citation
from app.services.memory import memory_store
from app.services.vector_store import vector_store


SYSTEM_PROMPT = """You are a precise research assistant. Answer questions using ONLY the provided document context.
If the context is insufficient, say you don't have enough information in the uploaded documents.
Always ground your answer in the sources. When referencing facts, mention the source filename and page when available.
Be concise but thorough."""

QA_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        (
            "human",
            """Conversation history:
{history}

Retrieved context:
{context}

Question: {question}

Provide a clear answer based on the context above. If you use specific information, it should come from the sources.""",
        ),
    ]
)


def _build_context(scored_docs) -> tuple[str, list[Citation]]:
    context_parts = []
    citations: list[Citation] = []

    for idx, hit in enumerate(scored_docs, start=1):
        meta = hit.document.metadata
        filename = meta.get("filename", "unknown")
        page = meta.get("page")
        page_label = f", page {page}" if page is not None else ""
        header = f"[Source {idx}: {filename}{page_label}]"
        context_parts.append(f"{header}\n{hit.document.page_content}")
        citations.append(
            Citation(
                document_id=meta.get("document_id", ""),
                filename=filename,
                page=page,
                chunk_index=meta.get("chunk_index", 0),
                content=hit.document.page_content[:500],
                score=round(hit.score, 4),
            )
        )

    return "\n\n".join(context_parts), citations


class RAGService:
    def __init__(self):
        self._llm: BaseChatModel | None = None

    def _get_llm(self) -> BaseChatModel:
        if self._llm is None:
            self._llm = get_chat_model()
        return self._llm

    def _retrieve(self, question: str, document_ids: list[str] | None):
        return vector_store.search(question, document_ids=document_ids)

    async def ask(
        self,
        question: str,
        session_id: str | None = None,
        document_ids: list[str] | None = None,
    ) -> tuple[str, str, list[Citation]]:
        session_id, _ = memory_store.get_or_create(session_id)
        hits = self._retrieve(question, document_ids)

        if not hits:
            answer = (
                "I couldn't find relevant information in the uploaded documents. "
                "Please upload PDFs related to your question and try again."
            )
            memory_store.add_exchange(session_id, question, answer)
            return answer, session_id, []

        context, citations = _build_context(hits)
        history = memory_store.get_history_text(session_id)

        chain = QA_PROMPT | self._get_llm()
        response = await chain.ainvoke(
            {"history": history or "None", "context": context, "question": question}
        )
        answer = response.content if hasattr(response, "content") else str(response)
        memory_store.add_exchange(session_id, question, answer)
        return answer, session_id, citations

    async def ask_stream(
        self,
        question: str,
        session_id: str | None = None,
        document_ids: list[str] | None = None,
    ) -> AsyncGenerator[str, None]:
        session_id, _ = memory_store.get_or_create(session_id)
        hits = self._retrieve(question, document_ids)

        if not hits:
            payload = {
                "type": "meta",
                "session_id": session_id,
                "citations": [],
            }
            yield f"data: {json.dumps(payload)}\n\n"
            answer = (
                "I couldn't find relevant information in the uploaded documents. "
                "Please upload PDFs related to your question and try again."
            )
            yield f"data: {json.dumps({'type': 'token', 'content': answer})}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
            memory_store.add_exchange(session_id, question, answer)
            return

        context, citations = _build_context(hits)
        history = memory_store.get_history_text(session_id)

        meta_payload = {
            "type": "meta",
            "session_id": session_id,
            "citations": [c.model_dump() for c in citations],
        }
        yield f"data: {json.dumps(meta_payload)}\n\n"

        chain = QA_PROMPT | self._get_llm()
        full_answer = ""
        async for chunk in chain.astream(
            {"history": history or "None", "context": context, "question": question}
        ):
            token = chunk.content if hasattr(chunk, "content") else str(chunk)
            if token:
                full_answer += token
                yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"

        memory_store.add_exchange(session_id, question, full_answer)
        yield f"data: {json.dumps({'type': 'done'})}\n\n"


rag_service = RAGService()
