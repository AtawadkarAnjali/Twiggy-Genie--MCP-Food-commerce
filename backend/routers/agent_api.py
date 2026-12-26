"""Genie AI Agent, Weather, and Evaluation Demo REST endpoints."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from agent.genie import chat_with_genie, stream_chat_with_genie
from backend.config import settings
from backend.database import get_db
from backend.models import ChatMessage, User
from backend.schemas import ChatRequest
from backend.security import get_current_user
from backend.services.weather import get_weather_recommendation

router = APIRouter(tags=["Genie AI Agent"])


@router.get("/api/agent/status")
def agent_status():
    return {
        "ai_configured": bool(settings.GEMINI_API_KEY),
        "mode": "gemini" if settings.GEMINI_API_KEY else "deterministic_fallback",
        "model": settings.GEMINI_MODEL if settings.GEMINI_API_KEY else None,
        "warning": (
            None
            if settings.GEMINI_API_KEY
            else "GEMINI_API_KEY is not set. Genie uses the safe deterministic MCP fallback."
        ),
        "supported_languages": ["en", "hinglish", "hi", "mr"],
        "mcp_endpoint": "/mcp",
        "mcp_tools_count": 8,
    }


@router.post("/api/agent/chat")
def agent_chat(
    payload: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return chat_with_genie(
        db=db,
        user=user,
        message=payload.message,
        session_id=payload.session_id,
        confirmation_id=payload.confirmation_id,
        high_value_confirmed=payload.high_value_confirmed,
        language=payload.language,
    )


@router.post("/api/agent/chat/stream")
def agent_chat_stream(
    payload: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Bonus G: Streamed SSE chat responses with real-time MCP tool progress."""
    def event_stream():
        for evt in stream_chat_with_genie(
            db=db,
            user=user,
            message=payload.message,
            session_id=payload.session_id,
            confirmation_id=payload.confirmation_id,
            high_value_confirmed=payload.high_value_confirmed,
            language=payload.language,
        ):
            yield f"event: {evt['event']}\ndata: {json.dumps(evt['data'], ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@router.get("/api/agent/history")
def agent_history(
    session_id: str = Query(default="default"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == user.id, ChatMessage.session_id == session_id)
        .order_by(ChatMessage.id.asc())
        .all()
    )
    return {
        "session_id": session_id,
        "messages": [
            {
                "id": r.id,
                "role": r.role,
                "content": r.content,
                "tool_trace": r.tool_trace or [],
                "metadata": r.metadata_json or {},
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
    }


@router.delete("/api/agent/history")
def clear_agent_history(
    session_id: str = Query(default="default"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(ChatMessage).filter(ChatMessage.user_id == user.id, ChatMessage.session_id == session_id).delete()
    db.commit()
    return {"cleared": True, "session_id": session_id}


@router.get("/api/weather")
def weather_picks(city: str = Query(default="Bengaluru")):
    return get_weather_recommendation(city)


@router.get("/api/eval/summary")
def get_eval_summary():
    """Return latest generated evaluation JSON report if available."""
    path = Path(__file__).resolve().parent.parent.parent / "docs" / "eval_results.json"
    if not path.exists():
        return {"available": False, "message": "Run `python scripts/run_eval.py` to generate evaluation results."}
    return {"available": True, **json.loads(path.read_text(encoding="utf-8"))}
