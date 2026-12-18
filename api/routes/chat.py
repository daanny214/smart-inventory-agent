import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agent.ask import system_prompt, turns, unchecked
from llm import gemini
from orders.messages import shop_name

from ..shop import Shop


class NewMessage(BaseModel):
    text: str


def _event(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


def router(shop: Shop, stream=None) -> APIRouter:
    """Chats with the assistant. `stream` replaces Gemini in tests."""
    r = APIRouter(prefix="/api/chats", tags=["ask"])
    write = stream or gemini.stream

    def find(chat_id: str) -> dict:
        try:
            return shop.chats.get(chat_id)
        except KeyError:
            raise HTTPException(404, f"No chat {chat_id}") from None

    @r.get("")
    def chats() -> list[dict]:
        return shop.chats.all()

    @r.post("")
    def create() -> dict:
        return shop.chats.create()

    @r.get("/{chat_id}")
    def chat(chat_id: str) -> dict:
        return find(chat_id)

    @r.delete("/{chat_id}")
    def delete(chat_id: str) -> dict:
        find(chat_id)
        shop.chats.delete(chat_id)
        return {"deleted": chat_id}

    @r.post("/{chat_id}/messages")
    def send(chat_id: str, body: NewMessage) -> StreamingResponse:
        """Save the owner's message, then stream the reply as server-sent events:
        {"delta": text} pieces, then {"done": true, "message": ...} or {"error": ...}."""
        text = body.text.strip()
        if not text:
            raise HTTPException(422, "Write a message.")
        if stream is None and not gemini.available():
            raise HTTPException(
                503, "The assistant needs a Gemini key. Add GEMINI_API_KEY to .env."
            )
        history = find(chat_id)["messages"]
        facts_text = shop.facts()
        shop.chats.add(chat_id, "owner", text)

        def events():
            pieces: list[str] = []
            try:
                for piece in write(
                    turns(history, text), system=system_prompt(shop_name(), facts_text)
                ):
                    pieces.append(piece)
                    yield _event({"delta": piece})
            except gemini.GeminiError as error:
                yield _event({"error": f"The assistant couldn't answer: {error}"})
            finally:
                answer = "".join(pieces).strip()
                if answer:
                    check = unchecked(answer, facts_text, text, history)
                    message = shop.chats.add(chat_id, "assistant", answer, unchecked=check)
                    yield _event({"done": True, "message": message})

        return StreamingResponse(events(), media_type="text/event-stream")

    return r
