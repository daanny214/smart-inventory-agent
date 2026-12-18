"""The owner's conversations with the assistant, kept between visits."""

import json
import uuid
from datetime import datetime
from pathlib import Path

DEFAULT_PATH = Path("state/chats.json")
TITLE_LENGTH = 60


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class ChatStore:
    def __init__(self, path: Path = DEFAULT_PATH):
        self.path = Path(path)

    def _load(self) -> list[dict]:
        return json.loads(self.path.read_text()) if self.path.exists() else []

    def _save(self, chats: list[dict]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(chats, indent=2, ensure_ascii=False))

    def all(self) -> list[dict]:
        """Newest first, without the messages."""
        chats = sorted(self._load(), key=lambda c: c["updated"], reverse=True)
        return [{k: v for k, v in c.items() if k != "messages"} for c in chats]

    def get(self, chat_id: str) -> dict:
        for chat in self._load():
            if chat["id"] == chat_id:
                return chat
        raise KeyError(f"No chat {chat_id}")

    def create(self) -> dict:
        chat = {
            "id": uuid.uuid4().hex[:12],
            "title": "New chat",
            "created": _now(),
            "updated": _now(),
            "messages": [],
        }
        self._save([*self._load(), chat])
        return chat

    def add(self, chat_id: str, role: str, text: str, **extra) -> dict:
        chats = self._load()
        chat = next((c for c in chats if c["id"] == chat_id), None)
        if chat is None:
            raise KeyError(f"No chat {chat_id}")
        message = {"role": role, "text": text, "at": _now(), **extra}
        chat["messages"].append(message)
        chat["updated"] = message["at"]
        if role == "owner" and chat["title"] == "New chat":
            title = " ".join(text.split())
            chat["title"] = title if len(title) <= TITLE_LENGTH else title[: TITLE_LENGTH - 1] + "…"
        self._save(chats)
        return message

    def delete(self, chat_id: str) -> None:
        chats = self._load()
        if not any(c["id"] == chat_id for c in chats):
            raise KeyError(f"No chat {chat_id}")
        self._save([c for c in chats if c["id"] != chat_id])
