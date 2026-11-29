from fastapi import APIRouter
from app.db.mongo import get_history, clear_history

router = APIRouter()

@router.get("/history/{session_id}")
def read_history(session_id: str):
    return {"session_id": session_id, "messages": get_history(session_id)}

@router.delete("/history/{session_id}")
def delete_history(session_id: str):
    clear_history(session_id)
    return {"status": "cleared"}