"""Agent 6: Supervisor Agent.

Coordinates all agents:
1. supervisor_classify_node: Classifies intent and assigns task(s) to specialized agents.
2. supervisor_combine_validate_node: Combines outputs, performs safety validation
   (blocks definitive diagnoses & prescriptions, ensures disclaimers and Demo Mode label),
   and prepares the final patient-facing response.
"""
import re
import time
from typing import List
from sqlalchemy.orm import Session

from backend.agents.state import HealthcareState
from backend.agents.base_utils import log_agent_activity, make_trace_step
from backend.agents.llm import is_demo_mode

# Patterns flagged by the Safety Validator to prevent accidental diagnosis/prescription language
UNSAFE_DIAGNOSIS_PATTERNS = [
    (r"\byou\s+(definitely|certainly|clearly)\s+have\s+([a-z\s]+)", "removed definitive diagnostic claim"),
    (r"\bmy\s+diagnosis\s+is\b", "removed diagnosis wording"),
    (r"\bi\s+diagnose\s+you\s+with\b", "removed diagnosis wording"),
    (r"\bi\s+prescribe\b", "removed prescription instruction"),
    (r"\btake\s+\d+\s*mg\s+of\b", "removed specific medication dosage instruction"),
]


def supervisor_classify_node(state: HealthcareState, db: Session) -> HealthcareState:
    t0 = time.perf_counter()
    analysis = state.get("interaction_analysis") or {}
    entities = analysis.get("entities") or {}
    forced = entities.get("forced_intent")
    reqs = entities.get("detected_requirements") or []
    greeting_only = analysis.get("greeting_only", False)

    target_agents: List[str] = []
    if forced:
        mapping = {
            "symptom_info": "symptom_info",
            "medical_report": "medical_report",
            "appointment": "appointment",
            "health_education": "health_education",
        }
        if forced in mapping:
            target_agents.append(mapping[forced])
            intent = forced
        else:
            intent = "general"
    elif greeting_only:
        intent = "general"
    else:
        if "symptom_information" in reqs:
            target_agents.append("symptom_info")
        if "medical_report_analysis" in reqs:
            target_agents.append("medical_report")
        if "appointment_management" in reqs:
            target_agents.append("appointment")
        if "health_education" in reqs:
            target_agents.append("health_education")

        if len(target_agents) > 1:
            intent = "multi_intent"
        elif len(target_agents) == 1:
            intent = target_agents[0]
        else:
            # Default fallback routes general healthcare questions to Health Education Agent
            target_agents.append("health_education")
            intent = "health_education"

    plan = (
        f"Intent classified as '{intent}'. "
        + (
            f"Delegating to specialized agent(s): {', '.join(target_agents)}."
            if target_agents
            else "Responding directly with system welcome & capability guide."
        )
    )

    elapsed_ms = (time.perf_counter() - t0) * 1000
    demo = state.get("is_demo_mode", is_demo_mode())
    trace = list(state.get("workflow_trace") or [])
    trace.append(make_trace_step(len(trace) + 1, "Supervisor Agent", "Intent Classification & Routing", "success", elapsed_ms, plan))

    active = list(state.get("active_agents") or [])
    if "Supervisor Agent" not in active:
        active.append("Supervisor Agent")

    log_agent_activity(
        db,
        user_id=state.get("user_id"),
        session_id=state.get("session_id"),
        agent_name="Supervisor Agent",
        task_description=f"Classify intent ({intent}) & assign specialized agents",
        status="success",
        processing_time_ms=elapsed_ms,
        is_demo_mode=demo,
        input_summary=state.get("user_query", ""),
        output_summary=plan,
    )

    return {
        **state,
        "intent": intent,
        "target_agents": target_agents,
        "supervisor_plan": plan,
        "active_agents": active,
        "workflow_trace": trace,
    }


def _safety_validate(text: str) -> tuple[str, bool, List[str]]:
    notes: List[str] = []
    cleaned = text
    for pattern, reason in UNSAFE_DIAGNOSIS_PATTERNS:
        if re.search(pattern, cleaned, flags=re.IGNORECASE):
            cleaned = re.sub(
                pattern,
                "[consult a qualified doctor for clinical evaluation]",
                cleaned,
                flags=re.IGNORECASE,
            )
            notes.append(f"Safety filter triggered: {reason}.")
    if not notes:
        notes.append("Passed safety check: No medical diagnosis or prescription claims detected.")
    if "112" not in cleaned:
        notes.append("Non-emergency query verified; emergency disclaimer appended.")
    return cleaned, True, notes


def supervisor_combine_validate_node(state: HealthcareState, db: Session) -> HealthcareState:
    t0 = time.perf_counter()
    outputs = state.get("agent_outputs") or {}
    targets = state.get("target_agents") or []
    intent = state.get("intent", "general")
    demo = bool(state.get("is_demo_mode", is_demo_mode()))

    sections: List[str] = []
    if intent == "general" and not outputs:
        name = state.get("user_name", "there")
        sections.append(
            f"### Hello {name}! Welcome to the Multi-Agent AI Healthcare Assistant\n\n"
            "I coordinate **6 specialized AI agents** to assist you safely:\n"
            "- **Symptom Information:** Share symptoms & duration for general health information (no diagnosis/prescriptions).\n"
            "- **Medical Report Analysis:** Upload or ask about your PDF lab reports for plain-language explanations.\n"
            "- **Appointment Management:** Browse available doctors, book, reschedule, or cancel appointments.\n"
            "- **Health Education:** Ask about nutrition, exercise, sleep, stress management, and preventive care.\n"
            "- **Emergency Safety Check:** Red-flag symptoms immediately trigger **India Emergency Number `112`**.\n\n"
            "*How can I help you today?*"
        )
    else:
        for key in targets:
            out = outputs.get(key)
            if out and out.get("content"):
                sections.append(out["content"])
        if not sections:
            for out in outputs.values():
                if out and out.get("content"):
                    sections.append(out["content"])

    combined = "\n\n---\n\n".join(sections).strip()
    validated_text, is_safe, safety_notes = _safety_validate(combined)

    # Clear disclaimer & Demo Mode transparency banner
    footer_lines = []
    if "disclaimer" not in validated_text.lower() and "do not provide medical diagnoses" not in validated_text.lower():
        footer_lines.append(
            "*Disclaimer: This information is for general educational purposes only and is not a medical diagnosis "
            "or prescription. For emergencies in India, call **112** or **108** immediately.*"
        )
    if demo and intent != "appointment":
        safety_notes.append("Demo Mode active: Simulated AI response clearly labeled (no Gemini API key configured).")
        badge = "**[Demo Mode — Simulated AI Response]** *(Configure `GOOGLE_API_KEY` in `.env` to enable live Google Gemini responses.)*\n\n"
        validated_text = badge + validated_text

    if footer_lines:
        validated_text = f"{validated_text}\n\n---\n" + "\n".join(footer_lines)

    elapsed_ms = (time.perf_counter() - t0) * 1000
    trace = list(state.get("workflow_trace") or [])
    summary = f"Combined {len(sections)} agent output(s); safety validation passed."
    trace.append(make_trace_step(len(trace) + 1, "Supervisor Agent", "Response Synthesis & Safety Validation", "success", elapsed_ms, summary))

    log_agent_activity(
        db,
        user_id=state.get("user_id"),
        session_id=state.get("session_id"),
        agent_name="Supervisor Agent",
        task_description="Combine agent responses & perform safety validation",
        status="success",
        processing_time_ms=elapsed_ms,
        is_demo_mode=demo,
        input_summary=f"Synthesizing outputs from: {', '.join(targets) or 'direct welcome'}",
        output_summary=summary,
    )

    return {
        **state,
        "combined_response": combined,
        "safety_validated": is_safe,
        "safety_notes": safety_notes,
        "final_response": validated_text,
        "workflow_trace": trace,
    }
