"""AI Healthcare Chatbot routes powered by LangGraph 6-agent orchestration."""
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.models.tables import User, Conversation
from backend.schemas.schemas import (
    ChatRequest,
    ChatResponse,
    ConversationOut,
    EmergencyCheckRequest,
)
from backend.utils.security import get_current_user
from backend.agents.emergency import check_emergency_warning
from backend.agents.graph import run_healthcare_workflow

router = APIRouter(prefix="/api/chat", tags=["AI Healthcare Chatbot"])


@router.post("/emergency-check")
def instant_emergency_check(payload: EmergencyCheckRequest):
    """Zero-latency deterministic emergency check (no AI/LLM call)."""
    info = check_emergency_warning(payload.text)
    if info:
        return {"emergency": True, "info": info}
    return {"emergency": False, "info": None}


@router.post("", response_model=ChatResponse)
def send_chat_message(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session_id = payload.session_id or f"chat-{uuid.uuid4().hex[:12]}"

    # Load recent conversation history for context
    history_rows = (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id, Conversation.session_id == session_id)
        .order_by(Conversation.created_at.desc())
        .limit(8)
        .all()
    )
    history = [{"role": r.role, "content": r.content} for r in reversed(history_rows)]

    # Save user message
    user_msg = Conversation(
        user_id=current_user.id,
        session_id=session_id,
        role="user",
        content=payload.message.strip(),
        active_agents=[],
        emergency_triggered=False,
        safety_validated=True,
        safety_notes=[],
        is_demo_mode=False,
        workflow_trace=[],
    )
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    # Execute actual LangGraph 6-agent workflow
    input_context = {}
    if payload.report_id:
        input_context["report_id"] = payload.report_id

    result = run_healthcare_workflow(
        db,
        user_id=current_user.id,
        user_name=current_user.full_name,
        session_id=session_id,
        user_query=payload.message.strip(),
        input_context=input_context,
        conversation_history=history,
    )

    emergency_triggered = bool(result.get("emergency_detected"))
    if emergency_triggered:
        user_msg.emergency_triggered = True
        user_msg.emergency_info = result.get("emergency_details")

    assistant_msg = Conversation(
        user_id=current_user.id,
        session_id=session_id,
        role="assistant",
        content=result.get("final_response", ""),
        intent=result.get("intent", "general"),
        active_agents=result.get("active_agents", []),
        emergency_triggered=emergency_triggered,
        emergency_info=result.get("emergency_details"),
        safety_validated=bool(result.get("safety_validated", True)),
        safety_notes=result.get("safety_notes", []),
        is_demo_mode=bool(result.get("is_demo_mode", False)),
        processing_time_ms=result.get("total_processing_ms", 0.0),
        workflow_trace=result.get("workflow_trace", []),
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return ChatResponse(
        session_id=session_id,
        user_message_id=user_msg.id,
        assistant_message_id=assistant_msg.id,
        response=assistant_msg.content,
        intent=assistant_msg.intent or "general",
        active_agents=assistant_msg.active_agents or [],
        emergency_triggered=emergency_triggered,
        emergency_info=assistant_msg.emergency_info,
        safety_validated=assistant_msg.safety_validated,
        safety_notes=assistant_msg.safety_notes or [],
        is_demo_mode=assistant_msg.is_demo_mode,
        processing_time_ms=assistant_msg.processing_time_ms or 0.0,
        workflow_trace=assistant_msg.workflow_trace or [],
        created_at=assistant_msg.created_at,
    )


@router.get("/sessions")
def list_sessions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Conversation.created_at.asc())
        .all()
    )
    sessions = {}
    for r in rows:
        s = sessions.setdefault(
            r.session_id,
            {
                "session_id": r.session_id,
                "title": r.content[:60] + ("..." if len(r.content) > 60 else ""),
                "message_count": 0,
                "emergency_triggered": False,
                "last_updated": r.created_at.isoformat(),
            },
        )
        s["message_count"] += 1
        if r.emergency_triggered:
            s["emergency_triggered"] = True
        s["last_updated"] = r.created_at.isoformat()
    return sorted(sessions.values(), key=lambda x: x["last_updated"], reverse=True)


@router.get("/history", response_model=List[ConversationOut])
def get_history(
    session_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Conversation).filter(Conversation.user_id == current_user.id)
    if session_id:
        q = q.filter(Conversation.session_id == session_id)
    return q.order_by(Conversation.created_at.asc()).all()


@router.delete("/history/{session_id}")
def delete_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    deleted = (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id, Conversation.session_id == session_id)
        .delete()
    )
    db.commit()
    return {"deleted_messages": deleted, "session_id": session_id}
