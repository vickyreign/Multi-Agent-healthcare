"""Doctors & Appointment Management API routes."""
import time
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.models.tables import User, Doctor, Appointment
from backend.schemas.schemas import (
    DoctorOut,
    AppointmentCreate,
    AppointmentReschedule,
    AppointmentOut,
)
from backend.utils.security import get_current_user, require_admin
from backend.agents.base_utils import log_agent_activity

router = APIRouter(prefix="/api", tags=["Doctors & Appointments"])


def _serialize_appointment(a: Appointment, db: Session) -> AppointmentOut:
    doc = db.query(Doctor).filter(Doctor.id == a.doctor_id).first()
    patient = db.query(User).filter(User.id == a.patient_id).first()
    return AppointmentOut(
        id=a.id,
        patient_id=a.patient_id,
        patient_name=patient.full_name if patient else None,
        doctor_id=a.doctor_id,
        doctor_name=doc.full_name if doc else None,
        doctor_specialization=doc.specialization if doc else None,
        hospital_branch=doc.hospital_branch if doc else None,
        consultation_fee=doc.consultation_fee if doc else None,
        appointment_date=a.appointment_date,
        appointment_time=a.appointment_time,
        reason=a.reason,
        status=a.status,
        notes=a.notes,
        created_by_agent=a.created_by_agent,
        created_at=a.created_at,
        updated_at=a.updated_at,
    )


@router.get("/doctors", response_model=List[DoctorOut])
def list_doctors(
    specialization: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Doctor).filter(Doctor.is_available == True)  # noqa: E712
    if specialization and specialization.lower() != "all":
        q = q.filter(Doctor.specialization.ilike(f"%{specialization}%"))
    if search:
        q = q.filter(
            Doctor.full_name.ilike(f"%{search}%")
            | Doctor.specialization.ilike(f"%{search}%")
            | Doctor.hospital_branch.ilike(f"%{search}%")
        )
    return q.order_by(Doctor.rating.desc(), Doctor.full_name.asc()).all()


@router.get("/doctors/{doctor_id}/slots")
def get_doctor_slots(
    doctor_id: int,
    date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    db: Session = Depends(get_db),
):
    doc = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found.")
    booked = {
        a.appointment_time
        for a in db.query(Appointment)
        .filter(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date == date,
            Appointment.status.in_(["scheduled", "rescheduled"]),
        )
        .all()
    }
    slots = [
        {"time": slot, "available": slot not in booked}
        for slot in (doc.available_slots or [])
    ]
    return {"doctor_id": doctor_id, "date": date, "slots": slots}


@router.get("/appointments", response_model=List[AppointmentOut])
def list_my_appointments(
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Appointment).filter(Appointment.patient_id == current_user.id)
    if status_filter and status_filter != "all":
        q = q.filter(Appointment.status == status_filter)
    rows = q.order_by(Appointment.appointment_date.desc(), Appointment.created_at.desc()).all()
    return [_serialize_appointment(r, db) for r in rows]


@router.post("/appointments", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
def book_appointment(
    payload: AppointmentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    t0 = time.perf_counter()
    doc = db.query(Doctor).filter(Doctor.id == payload.doctor_id, Doctor.is_available == True).first()  # noqa: E712
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected doctor is not available.")

    conflict = (
        db.query(Appointment)
        .filter(
            Appointment.doctor_id == doc.id,
            Appointment.appointment_date == payload.appointment_date,
            Appointment.appointment_time == payload.appointment_time,
            Appointment.status.in_(["scheduled", "rescheduled"]),
        )
        .first()
    )
    if conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"{doc.full_name} is already booked on {payload.appointment_date} at {payload.appointment_time}.",
        )

    appt = Appointment(
        patient_id=current_user.id,
        doctor_id=doc.id,
        appointment_date=payload.appointment_date,
        appointment_time=payload.appointment_time,
        reason=payload.reason,
        notes=payload.notes,
        status="scheduled",
        created_by_agent=False,
    )
    db.add(appt)
    db.commit()
    db.refresh(appt)

    log_agent_activity(
        db,
        user_id=current_user.id,
        session_id=f"appt-{appt.id}",
        agent_name="Appointment Management Agent",
        task_description=f"Book appointment #{appt.id} with {doc.full_name}",
        status="success",
        processing_time_ms=(time.perf_counter() - t0) * 1000,
        is_demo_mode=False,
        input_summary=f"{payload.appointment_date} {payload.appointment_time}",
        output_summary="Appointment confirmed in database.",
    )
    return _serialize_appointment(appt, db)


@router.put("/appointments/{appointment_id}/reschedule", response_model=AppointmentOut)
def reschedule_appointment(
    appointment_id: int,
    payload: AppointmentReschedule,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    t0 = time.perf_counter()
    appt = (
        db.query(Appointment)
        .filter(Appointment.id == appointment_id, Appointment.patient_id == current_user.id)
        .first()
    )
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")
    if appt.status in ("cancelled", "completed"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reschedule an appointment that is already {appt.status}.",
        )

    conflict = (
        db.query(Appointment)
        .filter(
            Appointment.doctor_id == appt.doctor_id,
            Appointment.appointment_date == payload.appointment_date,
            Appointment.appointment_time == payload.appointment_time,
            Appointment.status.in_(["scheduled", "rescheduled"]),
            Appointment.id != appt.id,
        )
        .first()
    )
    if conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That slot is already reserved. Please pick another time.",
        )

    appt.appointment_date = payload.appointment_date
    appt.appointment_time = payload.appointment_time
    appt.status = "rescheduled"
    if payload.notes:
        appt.notes = payload.notes
    db.commit()
    db.refresh(appt)

    log_agent_activity(
        db,
        user_id=current_user.id,
        session_id=f"appt-{appt.id}",
        agent_name="Appointment Management Agent",
        task_description=f"Reschedule appointment #{appt.id}",
        status="success",
        processing_time_ms=(time.perf_counter() - t0) * 1000,
        is_demo_mode=False,
        input_summary=f"New slot: {payload.appointment_date} {payload.appointment_time}",
        output_summary="Appointment updated in database.",
    )
    return _serialize_appointment(appt, db)


@router.put("/appointments/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel_appointment(
    appointment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    t0 = time.perf_counter()
    appt = (
        db.query(Appointment)
        .filter(Appointment.id == appointment_id, Appointment.patient_id == current_user.id)
        .first()
    )
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")
    if appt.status == "cancelled":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Appointment is already cancelled.")

    appt.status = "cancelled"
    db.commit()
    db.refresh(appt)

    log_agent_activity(
        db,
        user_id=current_user.id,
        session_id=f"appt-{appt.id}",
        agent_name="Appointment Management Agent",
        task_description=f"Cancel appointment #{appt.id}",
        status="success",
        processing_time_ms=(time.perf_counter() - t0) * 1000,
        is_demo_mode=False,
        input_summary=f"Appointment #{appt.id}",
        output_summary="Appointment marked cancelled.",
    )
    return _serialize_appointment(appt, db)


@router.put("/appointments/{appointment_id}/complete", response_model=AppointmentOut)
def mark_appointment_completed(
    appointment_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")
    appt.status = "completed"
    db.commit()
    db.refresh(appt)
    return _serialize_appointment(appt, db)
