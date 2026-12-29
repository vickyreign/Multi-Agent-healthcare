"""Agent 4: Appointment Management Agent.

Displays available doctors, books appointments, reschedules appointments,
cancels appointments, and maintains appointment history directly against SQLAlchemy DB.
"""
import re
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from backend.agents.state import HealthcareState
from backend.agents.base_utils import log_agent_activity, make_trace_step
from backend.models.tables import Doctor, Appointment


def _parse_requested_date(query: str) -> Optional[str]:
    q = query.lower()
    m = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", q)
    if m:
        return m.group(1)
    today = datetime.now().date()
    if "tomorrow" in q:
        return (today + timedelta(days=1)).isoformat()
    if "today" in q:
        return today.isoformat()
    weekdays = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    for idx, wd in enumerate(weekdays):
        if wd in q:
            delta = (idx - today.weekday()) % 7
            if delta == 0:
                delta = 7
            return (today + timedelta(days=delta)).isoformat()
    return None


def _normalize_time_slot(raw_time: Optional[str]) -> Optional[str]:
    if not raw_time:
        return None
    t = raw_time.strip().upper().replace(".", "")
    m = re.match(r"^(\d{1,2})(?::(\d{2}))?\s*(AM|PM)?$", t)
    if not m:
        return None
    hour = int(m.group(1))
    minute = int(m.group(2) or 0)
    ampm = m.group(3)
    if not ampm:
        ampm = "AM" if 8 <= hour <= 11 else "PM"
    if hour == 0:
        hour = 12
    if hour > 12:
        hour -= 12
        ampm = "PM"
    return f"{hour:02d}:{minute:02d} {ampm}"


def _find_matching_doctor(db: Session, query: str) -> Optional[Doctor]:
    q = query.lower()
    doctors = db.query(Doctor).filter(Doctor.is_available == True).all()  # noqa: E712
    # Match explicit doctor name first
    for doc in doctors:
        parts = [p.lower() for p in doc.full_name.replace("Dr.", "").split() if len(p) > 2]
        if any(p in q for p in parts):
            return doc
    # Match specialization keywords
    spec_map = {
        "cardiology": ["cardio", "heart", "bp", "blood pressure", "cholesterol"],
        "dermatology": ["derma", "skin", "rash", "acne", "hair"],
        "general medicine": ["general", "physician", "fever", "cold", "cough", "checkup"],
        "pediatrics": ["pediatric", "child", "baby", "kid"],
        "orthopedics": ["ortho", "bone", "joint", "knee", "back"],
        "neurology": ["neuro", "migraine", "headache", "nerve"],
        "endocrinology": ["endocrin", "thyroid", "diabetes", "sugar", "pcos"],
        "gynecology": ["gynec", "women", "pregnancy", "period"],
    }
    for spec, kws in spec_map.items():
        if any(k in q for k in kws):
            for doc in doctors:
                if doc.specialization.lower() == spec:
                    return doc
    return None


def appointment_agent_node(state: HealthcareState, db: Session) -> HealthcareState:
    t0 = time.perf_counter()
    user_id = state.get("user_id")
    query = state.get("user_query", "").strip()
    q = query.lower()
    db_actions: List[Dict[str, Any]] = list(state.get("db_actions") or [])
    summary_note = ""

    # 1. Cancel appointment intent
    if "cancel" in q:
        id_match = re.search(r"#?\b(\d+)\b", q)
        appt = None
        if id_match:
            appt = db.query(Appointment).filter(
                Appointment.id == int(id_match.group(1)),
                Appointment.patient_id == user_id,
                Appointment.status.in_(["scheduled", "rescheduled"]),
            ).first()
        if not appt:
            appt = db.query(Appointment).filter(
                Appointment.patient_id == user_id,
                Appointment.status.in_(["scheduled", "rescheduled"]),
            ).order_by(Appointment.appointment_date.asc()).first()

        if appt:
            doc = db.query(Doctor).filter(Doctor.id == appt.doctor_id).first()
            appt.status = "cancelled"
            appt.notes = (appt.notes or "") + " | Cancelled via AI Appointment Management Agent."
            db.commit()
            db_actions.append({"action": "cancelled", "appointment_id": appt.id})
            response_text = (
                f"### Appointment Cancelled\n"
                f"I have cancelled appointment **#{appt.id}** with **{doc.full_name if doc else 'your doctor'}** "
                f"previously scheduled for **{appt.appointment_date} at {appt.appointment_time}**.\n\n"
                f"You can book a new slot anytime in the **Appointments** module or ask me right here."
            )
            summary_note = f"Cancelled appointment #{appt.id}."
        else:
            response_text = (
                "### No Active Appointments to Cancel\n"
                "I couldn't find any active scheduled or rescheduled appointments under your account. "
                "View your full history in the **Appointment History** page."
            )
            summary_note = "No active appointments found to cancel."

    # 2. Reschedule appointment intent
    elif "reschedule" in q or "move my appointment" in q or "change my appointment" in q:
        new_date = _parse_requested_date(query)
        time_match = re.search(r"\b(\d{1,2}(?::\d{2})?\s*(?:am|pm))\b", q, re.IGNORECASE)
        new_time = _normalize_time_slot(time_match.group(1)) if time_match else None
        appt = db.query(Appointment).filter(
            Appointment.patient_id == user_id,
            Appointment.status.in_(["scheduled", "rescheduled"]),
        ).order_by(Appointment.appointment_date.asc()).first()

        if appt and (new_date or new_time):
            doc = db.query(Doctor).filter(Doctor.id == appt.doctor_id).first()
            old_str = f"{appt.appointment_date} at {appt.appointment_time}"
            if new_date:
                appt.appointment_date = new_date
            if new_time:
                appt.appointment_time = new_time
            appt.status = "rescheduled"
            db.commit()
            db_actions.append({"action": "rescheduled", "appointment_id": appt.id})
            response_text = (
                f"### Appointment Rescheduled\n"
                f"Appointment **#{appt.id}** with **{doc.full_name if doc else 'Doctor'}** has been updated:\n"
                f"- **Previous:** {old_str}\n"
                f"- **New Slot:** **{appt.appointment_date} at {appt.appointment_time}**\n"
                f"- **Status:** Rescheduled"
            )
            summary_note = f"Rescheduled appointment #{appt.id} to {appt.appointment_date} {appt.appointment_time}."
        elif appt:
            response_text = (
                f"### Ready to Reschedule Appointment #{appt.id}\n"
                f"Your upcoming appointment is on **{appt.appointment_date} at {appt.appointment_time}**. "
                "Please reply with the new date and time (e.g., *\"Reschedule my appointment to tomorrow at 11:30 AM\"*) "
                "or update it directly from the **Appointment History** page."
            )
            summary_note = "Requested preferred new date/time for reschedule."
        else:
            response_text = "You don't have an active appointment to reschedule right now. Would you like to book one?"
            summary_note = "No active appointment to reschedule."

    # 3. View appointment history / upcoming appointments
    elif any(phrase in q for phrase in ["my appointment", "appointment history", "upcoming appointment", "show appointment", "list appointment"]):
        appts = (
            db.query(Appointment)
            .filter(Appointment.patient_id == user_id)
            .order_by(Appointment.appointment_date.desc())
            .limit(8)
            .all()
        )
        if not appts:
            response_text = (
                "### Your Appointments\n"
                "You currently have no appointments on record. Ask me to list available doctors or visit the **Appointments** page to book one!"
            )
            summary_note = "Checked appointment history (0 records)."
        else:
            lines = ["### Your Recent & Upcoming Appointments"]
            for a in appts:
                doc = db.query(Doctor).filter(Doctor.id == a.doctor_id).first()
                lines.append(
                    f"- **#{a.id}** | **{doc.full_name if doc else 'Doctor'}** ({doc.specialization if doc else ''}) — "
                    f"`{a.appointment_date}` at `{a.appointment_time}` | Status: **{a.status.upper()}**"
                )
            lines.append("\nYou can say *\"cancel appointment #<id>\"* or manage bookings in **Appointment History**.")
            response_text = "\n".join(lines)
            summary_note = f"Returned {len(appts)} appointment records."

    # 4. Book appointment intent
    elif any(w in q for w in ["book", "schedule", "make an appointment", "need an appointment", "reserve"]):
        doc = _find_matching_doctor(db, query)
        req_date = _parse_requested_date(query)
        time_match = re.search(r"\b(\d{1,2}(?::\d{2})?\s*(?:am|pm))\b", q, re.IGNORECASE)
        req_time = _normalize_time_slot(time_match.group(1)) if time_match else None

        if doc and req_date:
            chosen_time = req_time or (doc.available_slots[0] if doc.available_slots else "10:30 AM")
            conflict = (
                db.query(Appointment)
                .filter(
                    Appointment.doctor_id == doc.id,
                    Appointment.appointment_date == req_date,
                    Appointment.appointment_time == chosen_time,
                    Appointment.status.in_(["scheduled", "rescheduled"]),
                )
                .first()
            )
            if conflict:
                alt_slots = [s for s in (doc.available_slots or []) if s != chosen_time]
                response_text = (
                    f"### Slot Already Booked\n"
                    f"**{doc.full_name}** is already booked on **{req_date} at {chosen_time}**.\n"
                    f"Available alternative slots include: {', '.join(alt_slots[:4]) or 'please check the Appointments page'}."
                )
                summary_note = f"Slot conflict detected for {doc.full_name} on {req_date} {chosen_time}."
            else:
                new_appt = Appointment(
                    patient_id=user_id,
                    doctor_id=doc.id,
                    appointment_date=req_date,
                    appointment_time=chosen_time,
                    reason=query[:220],
                    status="scheduled",
                    notes="Booked automatically by Appointment Management Agent.",
                    created_by_agent=True,
                )
                db.add(new_appt)
                db.commit()
                db.refresh(new_appt)
                db_actions.append({"action": "booked", "appointment_id": new_appt.id})
                response_text = (
                    f"### Appointment Confirmed! (#{new_appt.id})\n"
                    f"- **Doctor:** {doc.full_name} ({doc.specialization})\n"
                    f"- **Location:** {doc.hospital_branch}\n"
                    f"- **Date & Time:** **{req_date}** at **{chosen_time}**\n"
                    f"- **Consultation Fee:** ₹{int(doc.consultation_fee)}\n"
                    f"- **Status:** Scheduled\n\n"
                    f"You can view, reschedule, or cancel this anytime in **Appointment History**."
                )
                summary_note = f"Booked appointment #{new_appt.id} with {doc.full_name} on {req_date} {chosen_time}."
        else:
            doctors = db.query(Doctor).filter(Doctor.is_available == True).limit(6).all()  # noqa: E712
            lines = ["### Available Doctors to Book"]
            for d in doctors:
                slots_preview = ", ".join((d.available_slots or [])[:3])
                lines.append(
                    f"- **{d.full_name}** — {d.specialization} | ₹{int(d.consultation_fee)} | "
                    f"Branch: {d.hospital_branch} | Slots: {slots_preview}"
                )
            lines.append(
                "\nTo book directly in chat, tell me the **doctor/specialization**, **date**, and **time** — for example:\n"
                "> *\"Book an appointment with a Cardiologist tomorrow at 10:30 AM\"*\n\n"
                "Or use the interactive slot picker on the **Appointments** page."
            )
            response_text = "\n".join(lines)
            summary_note = "Listed available doctors and asked for date/slot confirmation."

    # 5. Default: List available doctors
    else:
        matched_doc = _find_matching_doctor(db, query)
        if matched_doc:
            doctors = db.query(Doctor).filter(Doctor.specialization == matched_doc.specialization, Doctor.is_available == True).all()  # noqa: E712
        else:
            doctors = db.query(Doctor).filter(Doctor.is_available == True).all()  # noqa: E712
        lines = ["### Available Doctors & Consultation Slots"]
        for d in doctors:
            days = ", ".join(d.available_days or [])
            slots = ", ".join((d.available_slots or [])[:4])
            lines.append(
                f"- **{d.full_name}** ({d.specialization}, {d.experience_years} yrs exp, ★ {d.rating})\n"
                f"  - {d.qualification} · {d.hospital_branch} · ₹{int(d.consultation_fee)}\n"
                f"  - Days: {days} | Slots: {slots}"
            )
        lines.append("\nYou can book, reschedule, or cancel appointments directly here or from the **Appointments** module.")
        response_text = "\n".join(lines)
        summary_note = f"Displayed {len(doctors)} available doctors."

    elapsed_ms = (time.perf_counter() - t0) * 1000
    outputs = dict(state.get("agent_outputs") or {})
    outputs["appointment"] = {
        "agent": "Appointment Management Agent",
        "content": response_text,
        "db_actions": db_actions,
        "is_demo_mode": state.get("is_demo_mode", True),
    }

    trace = list(state.get("workflow_trace") or [])
    trace.append(make_trace_step(len(trace) + 1, "Appointment Management Agent", "Doctor Lookup & Scheduling", "success", elapsed_ms, summary_note))

    active = list(state.get("active_agents") or [])
    if "Appointment Management Agent" not in active:
        active.append("Appointment Management Agent")

    log_agent_activity(
        db,
        user_id=user_id,
        session_id=state.get("session_id"),
        agent_name="Appointment Management Agent",
        task_description="Manage doctors, booking, rescheduling & cancellations",
        status="success",
        processing_time_ms=elapsed_ms,
        is_demo_mode=False,  # DB operations are always real, never simulated!
        input_summary=query,
        output_summary=summary_note,
    )

    return {
        **state,
        "agent_outputs": outputs,
        "active_agents": active,
        "workflow_trace": trace,
        "db_actions": db_actions,
    }
