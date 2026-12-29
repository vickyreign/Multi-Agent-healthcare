"""Helpers for agent activity logging and LangGraph workflow trace recording."""
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from backend.models.tables import AgentActivityLog


def utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def log_agent_activity(
    db: Optional[Session],
    *,
    user_id: Optional[int],
    session_id: Optional[str],
    agent_name: str,
    task_description: str,
    status: str,
    processing_time_ms: float,
    is_demo_mode: bool,
    input_summary: str = "",
    output_summary: str = "",
    error_message: Optional[str] = None,
) -> None:
    """Persist an agent execution log record in SQLAlchemy safely without breaking the workflow."""
    if db is None:
        return
    try:
        entry = AgentActivityLog(
            user_id=user_id,
            session_id=session_id,
            agent_name=agent_name,
            task_description=task_description[:250],
            status=status,
            input_summary=(input_summary or "")[:400],
            output_summary=(output_summary or "")[:400],
            processing_time_ms=round(float(processing_time_ms), 2),
            is_demo_mode=is_demo_mode,
            error_message=(error_message or None),
        )
        db.add(entry)
        db.commit()
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass


def make_trace_step(
    step_num: int,
    agent: str,
    action: str,
    status: str,
    processing_time_ms: float,
    summary: str,
) -> Dict[str, Any]:
    return {
        "step": step_num,
        "agent": agent,
        "action": action,
        "status": status,
        "processing_time_ms": round(float(processing_time_ms), 2),
        "summary": summary,
        "timestamp": utc_iso(),
    }
