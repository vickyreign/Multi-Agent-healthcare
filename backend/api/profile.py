"""Patient profile and dashboard summary routes."""
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.models.tables import (
    User,
    PatientProfile,
    Appointment,
    Doctor,
    MedicalReport,
    Conversation,
    AgentActivityLog,
)
from backend.schemas.schemas import PatientProfileOut, PatientProfileUpdate
from backend.utils.security import get_current_user
from backend.agents.llm import is_demo_mode
from backend.config import settings

router = APIRouter(prefix="/api", tags=["Profile & Dashboard"])


def _compute_bmi(height_cm, weight_kg):
    if not height_cm or not weight_kg or height_cm <= 0:
        return None, None
    h_m = height_cm / 100.0
    bmi = round(weight_kg / (h_m * h_m), 1)
    if bmi < 18.5:
        cat = "Underweight"
    elif bmi < 25.0:
        cat = "Normal Weight"
    elif bmi < 30.0:
        cat = "Overweight"
    else:
        cat = "Obese"
    return bmi, cat


def _serialize_profile(user: User, profile: PatientProfile) -> PatientProfileOut:
    bmi, bmi_cat = _compute_bmi(profile.height_cm, profile.weight_kg)
    return PatientProfileOut(
        id=profile.id,
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        date_of_birth=profile.date_of_birth,
        gender=profile.gender,
        blood_group=profile.blood_group,
        phone=profile.phone,
        address=profile.address,
        city=profile.city,
        emergency_contact_name=profile.emergency_contact_name,
        emergency_contact_phone=profile.emergency_contact_phone,
        allergies=profile.allergies,
        chronic_conditions=profile.chronic_conditions,
        current_medications=profile.current_medications,
        height_cm=profile.height_cm,
        weight_kg=profile.weight_kg,
        bmi=bmi,
        bmi_category=bmi_cat,
        updated_at=profile.updated_at,
    )


@router.get("/profile", response_model=PatientProfileOut)
def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
    if not profile:
        profile = PatientProfile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return _serialize_profile(current_user, profile)


@router.put("/profile", response_model=PatientProfileOut)
def update_profile(
    payload: PatientProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
    if not profile:
        profile = PatientProfile(user_id=current_user.id)
        db.add(profile)
        db.flush()

    data = payload.model_dump(exclude_unset=True)
    if "full_name" in data and data["full_name"]:
        current_user.full_name = data.pop("full_name").strip()
    else:
        data.pop("full_name", None)

    for field, value in data.items():
        if hasattr(profile, field):
            setattr(profile, field, value)

    db.commit()
    db.refresh(profile)
    db.refresh(current_user)
    return _serialize_profile(current_user, profile)


@router.get("/dashboard/summary")
def dashboard_summary(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    uid = current_user.id
    upcoming_appts = (
        db.query(Appointment)
        .filter(Appointment.patient_id == uid, Appointment.status.in_(["scheduled", "rescheduled"]))
        .order_by(Appointment.appointment_date.asc())
        .all()
    )
    next_appt_info = None
    if upcoming_appts:
        a = upcoming_appts[0]
        doc = db.query(Doctor).filter(Doctor.id == a.doctor_id).first()
        next_appt_info = {
            "id": a.id,
            "doctor_name": doc.full_name if doc else "Doctor",
            "specialization": doc.specialization if doc else "",
            "date": a.appointment_date,
            "time": a.appointment_time,
            "status": a.status,
            "branch": doc.hospital_branch if doc else "",
        }

    total_reports = db.query(MedicalReport).filter(MedicalReport.user_id == uid).count()
    latest_report = (
        db.query(MedicalReport)
        .filter(MedicalReport.user_id == uid)
        .order_by(MedicalReport.uploaded_at.desc())
        .first()
    )
    total_chats = (
        db.query(Conversation)
        .filter(Conversation.user_id == uid, Conversation.role == "user")
        .count()
    )
    total_appointments = db.query(Appointment).filter(Appointment.patient_id == uid).count()
    agent_runs = db.query(AgentActivityLog).filter(AgentActivityLog.user_id == uid).count()

    profile = db.query(PatientProfile).filter(PatientProfile.user_id == uid).first()
    bmi, bmi_cat = _compute_bmi(profile.height_cm, profile.weight_kg) if profile else (None, None)

    # 7-day activity trend for dashboard chart
    today = datetime.now(timezone.utc).date()
    recent_logs = (
        db.query(AgentActivityLog)
        .filter(AgentActivityLog.created_at >= datetime.now(timezone.utc) - timedelta(days=7))
        .all()
    )
    daily_counts = {(today - timedelta(days=i)).strftime("%b %d"): 0 for i in range(6, -1, -1)}
    for log in recent_logs:
        key = log.created_at.strftime("%b %d")
        if key in daily_counts:
            daily_counts[key] += 1
    activity_series = [{"day": k, "tasks": v} for k, v in daily_counts.items()]

    return {
        "user": {
            "id": current_user.id,
            "full_name": current_user.full_name,
            "role": current_user.role,
        },
        "kpis": {
            "upcoming_appointments": len(upcoming_appts),
            "total_appointments": total_appointments,
            "medical_reports": total_reports,
            "ai_conversations": total_chats,
            "agent_executions": agent_runs,
            "bmi": bmi,
            "bmi_category": bmi_cat,
            "blood_group": profile.blood_group if profile else None,
        },
        "next_appointment": next_appt_info,
        "latest_report": (
            {
                "id": latest_report.id,
                "filename": latest_report.filename,
                "report_type": latest_report.report_type,
                "abnormal_count": len(latest_report.abnormal_findings or []),
                "total_markers": len(latest_report.lab_values or []),
                "uploaded_at": latest_report.uploaded_at.isoformat(),
            }
            if latest_report
            else None
        ),
        "activity_series": activity_series,
        "is_demo_mode": is_demo_mode(),
        "emergency_number": settings.EMERGENCY_NUMBER,
        "ambulance_number": settings.AMBULANCE_NUMBER,
    }
