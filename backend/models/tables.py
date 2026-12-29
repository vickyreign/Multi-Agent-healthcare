"""SQLAlchemy ORM models for the Multi-Agent AI Healthcare Assistance System."""
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import relationship
from backend.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(160), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="patient")  # patient | admin
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    profile = relationship(
        "PatientProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    appointments = relationship(
        "Appointment",
        back_populates="patient",
        cascade="all, delete-orphan",
    )
    medical_reports = relationship(
        "MedicalReport",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    conversations = relationship(
        "Conversation",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    agent_logs = relationship(
        "AgentActivityLog",
        back_populates="user",
    )


class PatientProfile(Base):
    __tablename__ = "patient_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    date_of_birth = Column(String(20), nullable=True)
    gender = Column(String(30), nullable=True)
    blood_group = Column(String(10), nullable=True)
    phone = Column(String(30), nullable=True)
    address = Column(String(255), nullable=True)
    city = Column(String(80), nullable=True, default="Bengaluru")
    emergency_contact_name = Column(String(120), nullable=True)
    emergency_contact_phone = Column(String(30), nullable=True)
    allergies = Column(Text, nullable=True)
    chronic_conditions = Column(Text, nullable=True)
    current_medications = Column(Text, nullable=True)
    height_cm = Column(Float, nullable=True)
    weight_kg = Column(Float, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="profile")


class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    specialization = Column(String(100), nullable=False, index=True)
    qualification = Column(String(160), nullable=False)
    experience_years = Column(Integer, nullable=False, default=5)
    consultation_fee = Column(Float, nullable=False, default=600.0)
    hospital_branch = Column(String(160), nullable=False)
    available_days = Column(JSON, nullable=False, default=list)
    available_slots = Column(JSON, nullable=False, default=list)
    bio = Column(Text, nullable=True)
    rating = Column(Float, nullable=False, default=4.7)
    is_available = Column(Boolean, nullable=False, default=True)
    avatar_initials = Column(String(6), nullable=False, default="DR")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    appointments = relationship("Appointment", back_populates="doctor")


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    doctor_id = Column(Integer, ForeignKey("doctors.id", ondelete="CASCADE"), nullable=False, index=True)
    appointment_date = Column(String(20), nullable=False, index=True)  # YYYY-MM-DD
    appointment_time = Column(String(20), nullable=False)  # e.g. "10:00 AM"
    reason = Column(Text, nullable=True)
    status = Column(String(30), nullable=False, default="scheduled", index=True)
    # scheduled | rescheduled | completed | cancelled
    notes = Column(Text, nullable=True)
    created_by_agent = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    patient = relationship("User", back_populates="appointments")
    doctor = relationship("Doctor", back_populates="appointments")


class MedicalReport(Base):
    __tablename__ = "medical_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False, unique=True)
    file_size_bytes = Column(Integer, nullable=False, default=0)
    page_count = Column(Integer, nullable=False, default=1)
    report_type = Column(String(100), nullable=True, default="General Lab Report")
    extracted_text = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    abnormal_findings = Column(JSON, nullable=False, default=list)
    lab_values = Column(JSON, nullable=False, default=list)
    terminology_explanations = Column(JSON, nullable=False, default=list)
    recommendations = Column(JSON, nullable=False, default=list)
    is_demo_mode = Column(Boolean, nullable=False, default=True)
    uploaded_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="medical_reports")


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id = Column(String(80), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    intent = Column(String(60), nullable=True)
    active_agents = Column(JSON, nullable=False, default=list)
    emergency_triggered = Column(Boolean, nullable=False, default=False)
    emergency_info = Column(JSON, nullable=True)
    safety_validated = Column(Boolean, nullable=False, default=True)
    safety_notes = Column(JSON, nullable=False, default=list)
    is_demo_mode = Column(Boolean, nullable=False, default=True)
    processing_time_ms = Column(Float, nullable=True)
    workflow_trace = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="conversations")


class AgentActivityLog(Base):
    __tablename__ = "agent_activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    session_id = Column(String(80), nullable=True, index=True)
    agent_name = Column(String(80), nullable=False, index=True)
    task_description = Column(String(255), nullable=False)
    status = Column(String(20), nullable=False, default="success", index=True)  # success | failed | warning
    input_summary = Column(Text, nullable=True)
    output_summary = Column(Text, nullable=True)
    processing_time_ms = Column(Float, nullable=False, default=0.0)
    is_demo_mode = Column(Boolean, nullable=False, default=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    user = relationship("User", back_populates="agent_logs")


class HealthEducationArticle(Base):
    __tablename__ = "health_education_articles"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(60), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    summary = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    key_takeaways = Column(JSON, nullable=False, default=list)
    reading_time_min = Column(Integer, nullable=False, default=4)
    icon = Column(String(40), nullable=False, default="heart")
    updated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
