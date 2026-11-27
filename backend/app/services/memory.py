import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.messages import AIMessage, HumanMessage

from app.config import settings


class ConversationMemoryStore:
    def __init__(self):
        self._sessions: dict[str, InMemoryChatMessageHistory] = {}
        self._meta_path = Path(settings.upload_dir) / "sessions.json"
        self._meta: dict[str, dict] = self._load_meta()

    def _load_meta(self) -> dict:
        if not self._meta_path.exists():
            return {}
        return json.loads(self._meta_path.read_text())

    def _save_meta(self) -> None:
        self._meta_path.parent.mkdir(parents=True, exist_ok=True)
        self._meta_path.write_text(json.dumps(self._meta, indent=2))

    def create_session(self) -> str:
        session_id = str(uuid.uuid4())
        self._sessions[session_id] = InMemoryChatMessageHistory()
        self._meta[session_id] = {
            "session_id": session_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "message_count": 0,
        }
        self._save_meta()
        return session_id

    def get_or_create(self, session_id: str | None) -> tuple[str, InMemoryChatMessageHistory]:
        if session_id and session_id in self._meta:
            if session_id not in self._sessions:
                self._sessions[session_id] = InMemoryChatMessageHistory()
            return session_id, self._sessions[session_id]
        new_id = self.create_session()
        return new_id, self._sessions[new_id]

    def add_exchange(self, session_id: str, question: str, answer: str) -> None:
        history = self._sessions.setdefault(session_id, InMemoryChatMessageHistory())
        history.add_message(HumanMessage(content=question))
        history.add_message(AIMessage(content=answer))
        self._meta.setdefault(
            session_id,
            {
                "session_id": session_id,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "message_count": 0,
            },
        )
        self._meta[session_id]["message_count"] += 1
        self._save_meta()

    def get_history_text(self, session_id: str, max_turns: int = 5) -> str:
        history = self._sessions.get(session_id)
        if not history or not history.messages:
            return ""

        messages = history.messages[-(max_turns * 2) :]
        lines = []
        for msg in messages:
            role = "User" if isinstance(msg, HumanMessage) else "Assistant"
            lines.append(f"{role}: {msg.content}")
        return "\n".join(lines)

    def list_sessions(self) -> list[dict]:
        return sorted(
            self._meta.values(),
            key=lambda s: s.get("created_at", ""),
            reverse=True,
        )

    def count_sessions(self) -> int:
        return len(self._meta)


memory_store = ConversationMemoryStore()
