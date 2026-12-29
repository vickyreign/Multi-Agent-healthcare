"""Pydantic v2 request and response schemas."""
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field, ConfigDict


# ---------- Auth ----------
class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    phone: Optional[str] = None
    gender: Optional[str] = None
    blood_group: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Profile ----------
class PatientProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    blood_group: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    allergies: Optional[str] = None
    chronic_conditions: Optional[str] = None
    current_medications: Optional[str] = None
    height_cm: Optional[float] = Field(None, ge=30, le=300)
    weight_kg: Optional[float] = Field(None, ge=1, le=500)


class PatientProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    full_name: Optional[str] = None
    email: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    blood_group: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    allergies: Optional[str] = None
    chronic_conditions: Optional[str] = None
    current_medications: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    bmi: Optional[float] = None
    bmi_category: Optional[str] = None
    updated_at: datetime


# ---------- Doctors & Appointments ----------
class DoctorCreate(BaseModel):
    full_name: str = Field(..., min_length=3, max_length=120)
    specialization: str = Field(..., min_length=2, max_length=100)
    qualification: str = Field(..., min_length=2, max_length=160)
    experience_years: int = Field(5, ge=0, le=70)
    consultation_fee: float = Field(600.0, ge=0)
    hospital_branch: str = Field(..., min_length=2, max_length=160)
    available_days: List[str] = Field(default_factory=lambda: ["Mon", "Tue", "Wed", "Thu", "Fri"])
    available_slots: List[str] = Field(
        default_factory=lambda: ["09:30 AM", "10:30 AM", "11:30 AM", "02:30 PM", "04:00 PM", "05:30 PM"]
    )
    bio: Optional[str] = None
    rating: float = Field(4.7, ge=1.0, le=5.0)


class DoctorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    specialization: str
    qualification: str
    experience_years: int
    consultation_fee: float
    hospital_branch: str
    available_days: List[str]
    available_slots: List[str]
    bio: Optional[str] = None
    rating: float
    is_available: bool
    avatar_initials: str


class AppointmentCreate(BaseModel):
    doctor_id: int
    appointment_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    appointment_time: str = Field(..., min_length=3, max_length=20)
    reason: Optional[str] = Field(None, max_length=500)
    notes: Optional[str] = Field(None, max_length=500)


class AppointmentReschedule(BaseModel):
    appointment_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    appointment_time: str = Field(..., min_length=3, max_length=20)
    notes: Optional[str] = Field(None, max_length=500)


class AppointmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    patient_id: int
    patient_name: Optional[str] = None
    doctor_id: int
    doctor_name: Optional[str] = None
    doctor_specialization: Optional[str] = None
    hospital_branch: Optional[str] = None
    consultation_fee: Optional[float] = None
    appointment_date: str
    appointment_time: str
    reason: Optional[str] = None
    status: str
    notes: Optional[str] = None
    created_by_agent: bool
    created_at: datetime
    updated_at: datetime


# ---------- Chat & Multi-Agent ----------
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: Optional[str] = None
    report_id: Optional[int] = None


class EmergencyCheckRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=4000)


class WorkflowStep(BaseModel):
    step: int
    agent: str
    action: str
    status: str
    processing_time_ms: float
    summary: str
    timestamp: str


class ChatResponse(BaseModel):
    session_id: str
    user_message_id: int
    assistant_message_id: int
    response: str
    intent: str
    active_agents: List[str]
    emergency_triggered: bool
    emergency_info: Optional[Dict[str, Any]] = None
    safety_validated: bool
    safety_notes: List[str]
    is_demo_mode: bool
    processing_time_ms: float
    workflow_trace: List[Dict[str, Any]]
    created_at: datetime


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    session_id: str
    role: str
    content: str
    intent: Optional[str] = None
    active_agents: List[str]
    emergency_triggered: bool
    emergency_info: Optional[Dict[str, Any]] = None
    safety_validated: bool
    safety_notes: List[str]
    is_demo_mode: bool
    processing_time_ms: Optional[float] = None
    workflow_trace: List[Dict[str, Any]]
    created_at: datetime


# ---------- Symptoms ----------
class SymptomCheckRequest(BaseModel):
    symptoms: List[str] = Field(..., min_length=1, max_length=20)
    duration: str = Field(..., min_length=1, max_length=100)
    severity: str = Field("moderate", pattern="^(mild|moderate|severe)$")
    additional_notes: Optional[str] = Field(None, max_length=1500)
    session_id: Optional[str] = None


# ---------- Reports ----------
class MedicalReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    filename: str
    file_size_bytes: int
    page_count: int
    report_type: Optional[str] = None
    extracted_text: Optional[str] = None
    summary: Optional[str] = None
    abnormal_findings: List[Dict[str, Any]]
    lab_values: List[Dict[str, Any]]
    terminology_explanations: List[Dict[str, Any]]
    recommendations: List[str]
    is_demo_mode: bool
    uploaded_at: datetime


# ---------- Education ----------
class HealthArticleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    category: str
    title: str
    summary: str
    content: str
    key_takeaways: List[str]
    reading_time_min: int
    icon: str
    updated_at: datetime


class EducationAskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    category: Optional[str] = None


# ---------- Agent Monitoring ----------
class AgentLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: Optional[int] = None
    session_id: Optional[str] = None
    agent_name: str
    task_description: str
    status: str
    input_summary: Optional[str] = None
    output_summary: Optional[str] = None
    processing_time_ms: float
    is_demo_mode: bool
    error_message: Optional[str] = None
    created_at: datetime
