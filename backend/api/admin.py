"""Admin Dashboard API routes (strictly RBAC protected for admin role)."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.models.tables import (
    User,
    Doctor,
    Appointment,
    MedicalReport,
    Conversation,
    AgentActivityLog,
)
from backend.schemas.schemas import UserOut, DoctorCreate, DoctorOut, AppointmentOut
from backend.utils.security import require_admin
from backend.agents.llm import is_demo_mode
from backend.api.appointments import _serialize_appointment

router = APIRouter(prefix="/api/admin", tags=["Admin Dashboard"])


@router.get("/overview")
def admin_overview(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    total_users = db.query(User).count()
    active_users = db.query(User).filter(User.is_active == True).count()  # noqa: E712
    total_doctors = db.query(Doctor).count()
    total_appointments = db.query(Appointment).count()
    scheduled_appts = db.query(Appointment).filter(Appointment.status.in_(["scheduled", "rescheduled"])).count()
    completed_appts = db.query(Appointment).filter(Appointment.status == "completed").count()
    cancelled_appts = db.query(Appointment).filter(Appointment.status == "cancelled").count()
    total_reports = db.query(MedicalReport).count()
    total_queries = db.query(Conversation).filter(Conversation.role == "user").count()
    emergency_alerts = db.query(Conversation).filter(Conversation.emergency_triggered == True).count()  # noqa: E712
    total_agent_logs = db.query(AgentActivityLog).count()
    failed_agent_logs = db.query(AgentActivityLog).filter(AgentActivityLog.status == "failed").count()

    return {
        "kpis": {
            "total_users": total_users,
            "active_users": active_users,
            "total_doctors": total_doctors,
            "total_appointments": total_appointments,
            "scheduled_appointments": scheduled_appts,
            "completed_appointments": completed_appts,
            "cancelled_appointments": cancelled_appts,
            "total_reports": total_reports,
            "total_queries": total_queries,
            "emergency_alerts": emergency_alerts,
            "total_agent_logs": total_agent_logs,
            "failed_agent_logs": failed_agent_logs,
        },
        "appointment_status_chart": [
            {"name": "Scheduled", "value": scheduled_appts},
            {"name": "Completed", "value": completed_appts},
            {"name": "Cancelled", "value": cancelled_appts},
        ],
        "is_demo_mode": is_demo_mode(),
    }


@router.get("/users", response_model=List[UserOut])
def admin_list_users(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(User).order_by(User.created_at.desc()).all()


@router.put("/users/{user_id}/toggle-active", response_model=UserOut)
def toggle_user_active(
    user_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if user_id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot deactivate their own account.",
        )
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    user.is_active = not user.is_active
    db.commit()
    db.refresh(user)
    return user


@router.get("/appointments", response_model=List[AppointmentOut])
def admin_list_appointments(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(Appointment).order_by(Appointment.appointment_date.desc(), Appointment.created_at.desc()).all()
    return [_serialize_appointment(r, db) for r in rows]


@router.post("/doctors", response_model=DoctorOut, status_code=status.HTTP_201_CREATED)
def admin_create_doctor(
    payload: DoctorCreate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    parts = [p for p in payload.full_name.replace("Dr.", "").split() if p]
    initials = "".join(p[0].upper() for p in parts[:2]) or "DR"
    doc = Doctor(**payload.model_dump(), is_available=True, avatar_initials=initials)
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc
