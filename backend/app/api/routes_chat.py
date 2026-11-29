import json
from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.services.retrieval_qa import answer_query_stream
from app.db.mongo import save_message

router = APIRouter()


class ChatRequest(BaseModel):
    query: str
    chat_history: list = []
    document_id: Optional[str] = None
    session_id: Optional[str] = None  # NEW: chat history ke liye


def stream_and_save(request: ChatRequest):
    """
    Original stream ko as-is client tak bhejta hai, aur saath mein
    tokens jodta rehta hai. Stream khatam hone par poora jawab MongoDB mein save hota hai.
    """
    full_answer = ""
    citations = []

    # User ka sawaal pehle hi save kar lo
    if request.session_id:
        save_message(request.session_id, "user", request.query)

    try:
        for line in answer_query_stream(
            request.query, request.chat_history, request.document_id
        ):
            # Frontend ko line jaisi hai waisi hi bhejo
            yield line

            # Alag se parse karke jawab aur citations jama karo
            try:
                data = json.loads(line)
                if data.get("type") == "chunk":
                    full_answer += data.get("content", "")
                elif data.get("type") == "citations":
                    citations = data.get("citations", [])
            except Exception:
                continue
    finally:
        # Stream poori ho ya beech mein toote, jo bana wo save ho jayega
        if request.session_id and full_answer.strip():
            save_message(request.session_id, "assistant", full_answer, citations)


@router.post("/chat")
async def chat_with_docs(request: ChatRequest):
    try:
        return StreamingResponse(
            stream_and_save(request),
            media_type="application/x-ndjson",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))