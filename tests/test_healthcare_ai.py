"""Comprehensive test suite for the Multi-Agent AI Healthcare Assistance System.

Covers:
- User registration, login, JWT protection, RBAC admin guard
- Patient profile updates & BMI calculation
- Immediate emergency warning detection (India 112) with zero-LLM bypass
- Six-agent LangGraph routing (symptom, report, appointment, education, multi-intent, general)
- Safety validation (non-diagnostic guardrails)
- Medical report PDF upload, strict PDF validation, PyPDF extraction & reference-range flagging
- Appointment booking, slot conflict prevention, rescheduling, cancellation, history
- Agent monitoring dashboard endpoints & admin endpoints
"""
import io
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Use an isolated temporary SQLite database for tests
TEST_DB_PATH = PROJECT_ROOT / "test_healthcare_ai.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["GOOGLE_API_KEY"] = ""  # Guarantee deterministic Demo Mode in tests

from fastapi.testclient import TestClient  # noqa: E402
from backend.main import app  # noqa: E402
from backend.database.session import engine, init_db, SessionLocal  # noqa: E402
from backend.database.seed import seed_database  # noqa: E402
from backend.utils.pdf_utils import generate_sample_pdf_bytes  # noqa: E402
from backend.agents.emergency import check_emergency_warning  # noqa: E402


@pytest.fixture(scope="module")
def client():
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink(missing_ok=True)
    init_db()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    with TestClient(app) as c:
        yield c

    engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink(missing_ok=True)


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def get_token(client: TestClient, email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


# ---------- System & Auth ----------
def test_health_and_root(client):
    assert client.get("/").status_code == 200
    h = client.get("/api/health")
    assert h.status_code == 200
    data = h.json()
    assert data["agents_count"] == 6
    assert data["mode"] == "demo"


def test_register_login_and_auth_guard(client):
    # Unauthenticated request must fail
    assert client.get("/api/profile").status_code == 401
    assert client.get("/api/appointments").status_code == 401

    # Register new patient
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Student",
            "email": "student.test@example.com",
            "password": "StrongPassword@123",
            "phone": "+91 90000 11111",
            "blood_group": "O+",
        },
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    assert reg.json()["user"]["role"] == "patient"

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Dup User",
            "email": "student.test@example.com",
            "password": "StrongPassword@123",
        },
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad = client.post(
        "/api/auth/login",
        json={"email": "student.test@example.com", "password": "WrongPassword"},
    )
    assert bad.status_code == 401

    # Valid /me
    me = client.get("/api/auth/me", headers=auth_header(token))
    assert me.status_code == 200
    assert me.json()["email"] == "student.test@example.com"

    # Patient cannot access Admin routes (RBAC)
    assert client.get("/api/admin/overview", headers=auth_header(token)).status_code == 403


def test_profile_update_and_bmi(client):
    token = get_token(client, "student.test@example.com", "StrongPassword@123")
    res = client.put(
        "/api/profile",
        headers=auth_header(token),
        json={"height_cm": 170, "weight_kg": 68, "city": "Chennai", "allergies": "Peanuts"},
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["city"] == "Chennai"
    assert data["bmi"] == 23.5
    assert data["bmi_category"] == "Normal Weight"


# ---------- Emergency Handling ----------
def test_emergency_detector_rules():
    assert check_emergency_warning("I have mild headache since morning") is None

    cardiac = check_emergency_warning("I have severe chest pain and tightness")
    assert cardiac is not None
    assert cardiac["primary_number"] == "112"
    assert "Cardiac" in cardiac["categories"][0]

    breathing = check_emergency_warning("My father can't breathe right now")
    assert breathing is not None
    assert breathing["primary_number"] == "112"

    mental = check_emergency_warning("I am having suicidal thoughts and want to die")
    assert mental is not None
    assert any(h["number"] == "14416" for h in mental["helplines"])


def test_emergency_chat_bypasses_llm_immediately(client):
    token = get_token(client, "patient@healthai.demo", "Patient@123")
    # Zero-latency endpoint
    em = client.post("/api/chat/emergency-check", json={"text": "Severe chest pain radiating to left arm"})
    assert em.status_code == 200
    assert em.json()["emergency"] is True
    assert em.json()["info"]["primary_number"] == "112"

    # Full chat endpoint must short-circuit cleanly
    res = client.post(
        "/api/chat",
        headers=auth_header(token),
        json={"message": "I have crushing chest pain and difficulty breathing"},
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["emergency_triggered"] is True
    assert data["intent"] == "emergency"
    assert "112" in data["response"]
    assert data["emergency_info"]["primary_number"] == "112"
    assert "Patient Interaction Agent" not in data["active_agents"]  # bypassed!


# ---------- Multi-Agent LangGraph Routing ----------
def test_langgraph_agent_routing(client):
    token = get_token(client, "patient@healthai.demo", "Patient@123")

    # Symptom route
    r1 = client.post(
        "/api/chat",
        headers=auth_header(token),
        json={"message": "I have fever and cough for 3 days"},
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert "Symptom Information Agent" in d1["active_agents"]
    assert "Supervisor Agent" in d1["active_agents"]
    assert "Patient Interaction Agent" in d1["active_agents"]
    assert d1["safety_validated"] is True
    assert d1["is_demo_mode"] is True
    assert "Demo Mode" in d1["response"]
    assert len(d1["workflow_trace"]) >= 4

    # Health Education route
    r2 = client.post(
        "/api/chat",
        headers=auth_header(token),
        json={"message": "What nutrition and exercise plan keeps my energy high?"},
    )
    assert r2.status_code == 200
    assert "Health Education Agent" in r2.json()["active_agents"]

    # Medical Report route
    r3 = client.post(
        "/api/chat",
        headers=auth_header(token),
        json={"message": "Please explain my latest blood test report abnormal values"},
    )
    assert r3.status_code == 200
    assert "Medical Report Analysis Agent" in r3.json()["active_agents"]

    # Multi-intent route
    r4 = client.post(
        "/api/chat",
        headers=auth_header(token),
        json={"message": "I have fatigue, explain my blood report, and suggest a healthy diet"},
    )
    assert r4.status_code == 200
    d4 = r4.json()
    assert d4["intent"] == "multi_intent"
    assert "Symptom Information Agent" in d4["active_agents"]
    assert "Medical Report Analysis Agent" in d4["active_agents"]
    assert "Health Education Agent" in d4["active_agents"]


def test_symptom_checker_endpoint(client):
    token = get_token(client, "patient@healthai.demo", "Patient@123")
    res = client.post(
        "/api/symptoms/check",
        headers=auth_header(token),
        json={
            "symptoms": ["Headache", "Fatigue / Weakness"],
            "duration": "1–2 days",
            "severity": "mild",
            "additional_notes": "Working late on laptop",
        },
    )
    assert res.status_code == 200, res.text
    assert res.json()["emergency_triggered"] is False
    assert "Symptom Information Agent" in res.json()["active_agents"]


# ---------- Medical Report PDF Upload & Validation ----------
def test_medical_report_upload_and_validation(client):
    token = get_token(client, "patient@healthai.demo", "Patient@123")

    # Reject non-PDF extension
    bad_ext = client.post(
        "/api/reports/upload",
        headers=auth_header(token),
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert bad_ext.status_code == 400

    # Reject fake PDF (bad magic bytes)
    fake_pdf = client.post(
        "/api/reports/upload",
        headers=auth_header(token),
        files={"file": ("fake.pdf", b"NOT_A_REAL_PDF_FILE", "application/pdf")},
    )
    assert fake_pdf.status_code == 400

    # Upload real generated PDF with abnormal values
    pdf_bytes = generate_sample_pdf_bytes(
        "Unit Test Blood Panel",
        [
            "Hemoglobin: 10.5 g/dL (Ref: 12.0 - 17.5)",
            "WBC: 7500 /uL (Ref: 4000 - 11000)",
            "Total Cholesterol: 245 mg/dL (Ref: 120 - 200)",
            "HbA1c: 6.2 % (Ref: 4.0 - 5.6)",
        ],
    )
    up = client.post(
        "/api/reports/upload",
        headers=auth_header(token),
        files={"file": ("unit_test_panel.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
    )
    assert up.status_code == 201, up.text
    rep = up.json()
    assert len(rep["lab_values"]) >= 4
    abnormal_names = [a["name"] for a in rep["abnormal_findings"]]
    assert any("Hemoglobin" in n for n in abnormal_names)
    assert any("Cholesterol" in n for n in abnormal_names)
    assert any("HbA1c" in n for n in abnormal_names)

    # Download & delete
    dl = client.get(f"/api/reports/{rep['id']}/download", headers=auth_header(token))
    assert dl.status_code == 200
    assert dl.content.startswith(b"%PDF-")

    de = client.delete(f"/api/reports/{rep['id']}", headers=auth_header(token))
    assert de.status_code == 200


# ---------- Appointment Booking, Conflict, Reschedule, Cancel ----------
def test_appointment_lifecycle_and_agent_booking(client):
    token = get_token(client, "patient@healthai.demo", "Patient@123")
    docs = client.get("/api/doctors").json()
    assert len(docs) >= 6
    doc_id = docs[0]["id"]
    target_date = (datetime.now().date() + timedelta(days=5)).isoformat()
    slot = docs[0]["available_slots"][0]

    # Book
    b = client.post(
        "/api/appointments",
        headers=auth_header(token),
        json={"doctor_id": doc_id, "appointment_date": target_date, "appointment_time": slot, "reason": "Test checkup"},
    )
    assert b.status_code == 201, b.text
    appt_id = b.json()["id"]

    # Double-booking same slot must return 409
    conflict = client.post(
        "/api/appointments",
        headers=auth_header(token),
        json={"doctor_id": doc_id, "appointment_date": target_date, "appointment_time": slot},
    )
    assert conflict.status_code == 409

    # Reschedule
    new_slot = docs[0]["available_slots"][1]
    rs = client.put(
        f"/api/appointments/{appt_id}/reschedule",
        headers=auth_header(token),
        json={"appointment_date": target_date, "appointment_time": new_slot},
    )
    assert rs.status_code == 200
    assert rs.json()["status"] == "rescheduled"
    assert rs.json()["appointment_time"] == new_slot

    # Cancel
    cn = client.put(f"/api/appointments/{appt_id}/cancel", headers=auth_header(token))
    assert cn.status_code == 200
    assert cn.json()["status"] == "cancelled"

    # Natural language booking via AI Appointment Agent
    agent_date = (datetime.now().date() + timedelta(days=7)).isoformat()
    chat_book = client.post(
        "/api/chat",
        headers=auth_header(token),
        json={"message": f"Book an appointment with a Cardiologist on {agent_date} at 10:30 AM"},
    )
    assert chat_book.status_code == 200
    assert "Appointment Management Agent" in chat_book.json()["active_agents"]
    assert "Appointment Confirmed" in chat_book.json()["response"]


# ---------- Monitoring & Admin ----------
def test_monitoring_and_admin_endpoints(client):
    admin_token = get_token(client, "admin@healthai.demo", "Admin@123")

    st = client.get("/api/agents/status", headers=auth_header(admin_token))
    assert st.status_code == 200
    assert st.json()["summary"]["total_agents"] == 6

    logs = client.get("/api/agents/logs?limit=20", headers=auth_header(admin_token))
    assert logs.status_code == 200
    assert len(logs.json()) > 0

    metrics = client.get("/api/agents/metrics", headers=auth_header(admin_token))
    assert metrics.status_code == 200
    assert len(metrics.json()["agent_performance"]) == 6

    ov = client.get("/api/admin/overview", headers=auth_header(admin_token))
    assert ov.status_code == 200
    assert ov.json()["kpis"]["total_users"] >= 2
    assert ov.json()["kpis"]["emergency_alerts"] >= 1
