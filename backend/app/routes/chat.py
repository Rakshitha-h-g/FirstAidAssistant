from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from app.models.schemas import ChatMessage, ChatRequest, ChatResponse, SessionSummary
from app.services.ollama_client import ollama_client
from app.services.severity import chat_service

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    history = [{"role": item.role, "content": item.content} for item in request.history]
    response = await chat_service.generate_response(
        message=request.message,
        history=history,
        language=request.language,
    )

    if request.session_id:
        await _save_messages(request.session_id, request.message, response)

    return response


@router.post("/sessions/{session_id}/summary", response_model=SessionSummary)
async def summarize_session(session_id: str) -> SessionSummary:
    from app.services.rag import rag_service

    if rag_service.db is None:
        await rag_service.connect()

    assert rag_service.db is not None
    messages = await rag_service.db.messages.find({"session_id": session_id}).sort("created_at", 1).to_list(50)
    if not messages:
        raise HTTPException(status_code=404, detail="Session not found")

    transcript = "\n".join(f"{msg['role']}: {msg['content']}" for msg in messages)
    prompt = (
        "Summarize this first-aid conversation in 2-3 calm sentences for the user's records. "
        f"Transcript:\n{transcript}"
    )
    try:
        summary = await ollama_client.generate(prompt=prompt)
    except Exception:
        summary = "Emergency guidance session completed. Follow up with a healthcare provider if needed."

    last_assistant = next((msg for msg in reversed(messages) if msg["role"] == "assistant"), None)
    severity = last_assistant.get("severity", "low") if last_assistant else "low"
    emergency_type = last_assistant.get("emergency_type") if last_assistant else None

    return SessionSummary(
        session_id=session_id,
        summary=summary.strip(),
        severity=severity,
        emergency_type=emergency_type,
    )


async def _save_messages(session_id: str, user_message: str, response: ChatResponse) -> None:
    from app.services.rag import rag_service

    if rag_service.db is None:
        await rag_service.connect()

    if rag_service.db is None:
        return

    try:
        now = datetime.now(timezone.utc)
        await rag_service.db.sessions.update_one(
            {"session_id": session_id},
            {"$setOnInsert": {"created_at": now}, "$set": {"updated_at": now}},
            upsert=True,
        )
        await rag_service.db.messages.insert_many(
            [
                {
                    "session_id": session_id,
                    "role": "user",
                    "content": user_message,
                    "created_at": now,
                },
                {
                    "session_id": session_id,
                    "role": "assistant",
                    "content": response.reply,
                    "severity": response.severity,
                    "emergency_type": response.emergency_type,
                    "created_at": now,
                },
            ]
        )
    except Exception:
        return
