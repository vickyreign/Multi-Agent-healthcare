"""Agent 1: Patient Interaction Agent.

Interacts with patients, understands user queries, identifies patient requirements,
extracts key entities (duration, symptoms, specialization, dates), and forwards
structured context to the Supervisor Agent.
"""
import re
import time
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from backend.agents.state import HealthcareState
from backend.agents.base_utils import log_agent_activity, make_trace_step
from backend.agents.llm import is_demo_mode

DURATION_RE = re.compile(
    r"\b(\d+\s*(?:hour|hr|day|week|month|year)s?|since\s+(?:yesterday|morning|last\s+\w+)|for\s+\w+\s+days?)\b",
    re.IGNORECASE,
)

SPECIALIZATION_KEYWORDS = {
    "cardiology": ["heart", "cardiologist", "cardiac", "bp", "blood pressure", "cholesterol", "palpitation"],
    "dermatology": ["skin", "dermatologist", "rash", "acne", "eczema", "itching", "hair fall"],
    "general medicine": ["general physician", "fever", "cold", "cough", "flu", "weakness", "checkup", "physician"],
    "pediatrics": ["child", "baby", "pediatrician", "infant", "kid", "toddler"],
    "orthopedics": ["bone", "joint", "knee", "back pain", "orthopedic", "fracture", "sprain", "shoulder"],
    "neurology": ["migraine", "neurologist", "headache", "dizzy", "dizziness", "nerve", "numbness"],
    "endocrinology": ["thyroid", "diabetes", "sugar", "hba1c", "endocrinologist", "hormone", "pcos"],
    "gynecology": ["gynecologist", "period", "pregnancy", "menstrual", "women's health"],
}


def extract_entities(query: str) -> Dict[str, Any]:
    q = query.lower()
    durations = [m.group(0) for m in DURATION_RE.finditer(query)]
    matched_specs: List[str] = []
    for spec, keywords in SPECIALIZATION_KEYWORDS.items():
        if any(k in q for k in keywords):
            matched_specs.append(spec.title())

    requirements = []
    if any(w in q for w in ["symptom", "pain", "fever", "cough", "headache", "rash", "nausea", "dizzy", "tired", "fatigue", "ache", "sore", "cold", "itch", "vomit", "diarrhea"]):
        requirements.append("symptom_information")
    if any(w in q for w in ["report", "pdf", "blood test", "lab", "cbc", "lipid", "hemoglobin", "cholesterol", "hba1c", "tsh", "reference range", "abnormal", "result"]):
        requirements.append("medical_report_analysis")
    if any(w in q for w in ["appointment", "book", "schedule", "reschedule", "cancel", "doctor", "slot", "consultation", "visit", "available"]):
        requirements.append("appointment_management")
    if any(w in q for w in ["diet", "nutrition", "exercise", "workout", "sleep", "stress", "prevent", "healthy", "lifestyle", "hydration", "water", "vitamin", "bmi", "weight", "wellness", "food"]):
        requirements.append("health_education")

    date_match = re.search(r"\b(\d{4}-\d{2}-\d{2}|tomorrow|today|next\s+(?:mon|tue|wed|thu|fri|sat|sun)\w*)\b", q)
    time_match = re.search(r"\b(\d{1,2}:\d{2}\s*(?:am|pm)?|\d{1,2}\s*(?:am|pm))\b", q)

    return {
        "durations": durations,
        "possible_specializations": matched_specs,
        "detected_requirements": requirements or ["general_query"],
        "mentioned_date": date_match.group(1) if date_match else None,
        "mentioned_time": time_match.group(1).upper() if time_match else None,
        "word_count": len(query.split()),
        "has_question": "?" in query or q.startswith(("what", "how", "why", "can", "when", "where", "which", "should", "is ", "are ", "do ")),
    }


def patient_interaction_node(state: HealthcareState, db: Session) -> HealthcareState:
    t0 = time.perf_counter()
    query = state.get("user_query", "").strip()
    ctx = state.get("input_context") or {}
    entities = extract_entities(query)

    if ctx.get("forced_intent"):
        entities["forced_intent"] = ctx["forced_intent"]
    if ctx.get("report_id"):
        entities["report_id"] = ctx["report_id"]
        if "medical_report_analysis" not in entities["detected_requirements"]:
            entities["detected_requirements"].insert(0, "medical_report_analysis")

    analysis = {
        "cleaned_query": query,
        "patient_name": state.get("user_name", "Patient"),
        "entities": entities,
        "forwarded_to": "Supervisor Agent",
        "greeting_only": query.lower().strip("!., ") in {"hi", "hello", "hey", "good morning", "good evening", "good afternoon", "help", "namaste"},
    }

    elapsed_ms = (time.perf_counter() - t0) * 1000
    demo = state.get("is_demo_mode", is_demo_mode())
    trace = list(state.get("workflow_trace") or [])
    req_str = ", ".join(entities["detected_requirements"])
    summary = f"Parsed query ({entities['word_count']} words); identified requirements: {req_str}."
    trace.append(make_trace_step(len(trace) + 1, "Patient Interaction Agent", "Query Understanding & Entity Extraction", "success", elapsed_ms, summary))

    active = list(state.get("active_agents") or [])
    if "Patient Interaction Agent" not in active:
        active.append("Patient Interaction Agent")

    log_agent_activity(
        db,
        user_id=state.get("user_id"),
        session_id=state.get("session_id"),
        agent_name="Patient Interaction Agent",
        task_description="Understand patient query & extract requirements",
        status="success",
        processing_time_ms=elapsed_ms,
        is_demo_mode=demo,
        input_summary=query,
        output_summary=summary,
    )

    return {
        **state,
        "interaction_analysis": analysis,
        "active_agents": active,
        "workflow_trace": trace,
    }
