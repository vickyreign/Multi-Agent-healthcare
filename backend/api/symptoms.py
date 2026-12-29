"""Symptom Information Checker API route (strictly non-diagnostic + instant emergency check)."""
import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.models.tables import User
from backend.schemas.schemas import SymptomCheckRequest
from backend.utils.security import get_current_user
from backend.agents.graph import run_healthcare_workflow

router = APIRouter(prefix="/api/symptoms", tags=["Symptom Information Checker"])


@router.post("/check")
def check_symptoms(
    payload: SymptomCheckRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session_id = payload.session_id or f"sym-{uuid.uuid4().hex[:10]}"
    query_text = (
        f"I have the following symptoms: {', '.join(payload.symptoms)}. "
        f"Duration: {payload.duration}. Severity: {payload.severity}."
    )
    if payload.additional_notes:
        query_text += f" Notes: {payload.additional_notes}"

    result = run_healthcare_workflow(
        db,
        user_id=current_user.id,
        user_name=current_user.full_name,
        session_id=session_id,
        user_query=query_text,
        input_context={
            "forced_intent": "symptom_info",
            "symptoms": payload.symptoms,
            "duration": payload.duration,
            "severity": payload.severity,
            "additional_notes": payload.additional_notes or "",
        },
    )

    return {
        "session_id": session_id,
        "symptoms": payload.symptoms,
        "duration": payload.duration,
        "severity": payload.severity,
        "emergency_triggered": bool(result.get("emergency_detected")),
        "emergency_info": result.get("emergency_details"),
        "response": result.get("final_response", ""),
        "active_agents": result.get("active_agents", []),
        "safety_validated": bool(result.get("safety_validated", True)),
        "safety_notes": result.get("safety_notes", []),
        "is_demo_mode": bool(result.get("is_demo_mode", False)),
        "processing_time_ms": result.get("total_processing_ms", 0.0),
        "workflow_trace": result.get("workflow_trace", []),
    }
