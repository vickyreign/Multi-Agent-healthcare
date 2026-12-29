"""LangGraph StateGraph orchestrating all 6 healthcare AI agents.

Workflow:
    START
      ↓
    emergency_check (deterministic zero-LLM safety gate)
      ├── [emergency] → emergency_bypass (India 112 alert) → END
      └── [normal]    → patient_interaction (Agent 1)
                          ↓
                        supervisor_classify (Agent 6)
                          ↓
                        specialized_router → one or more of:
                          • Symptom Information Agent (Agent 2)
                          • Medical Report Analysis Agent (Agent 3)
                          • Appointment Management Agent (Agent 4)
                          • Health Education Agent (Agent 5)
                          ↓
                        supervisor_combine_validate (Agent 6)
                          ↓
                        END
"""
import time
from typing import Any, Dict, List
from langgraph.graph import StateGraph, START, END
from sqlalchemy.orm import Session

from backend.agents.state import HealthcareState
from backend.agents.emergency import check_emergency_warning, format_emergency_message
from backend.agents.base_utils import log_agent_activity, make_trace_step
from backend.agents.llm import is_demo_mode
from backend.agents.patient_interaction_agent import patient_interaction_node
from backend.agents.symptom_info_agent import symptom_info_node
from backend.agents.medical_report_agent import medical_report_node
from backend.agents.appointment_agent import appointment_agent_node
from backend.agents.health_education_agent import health_education_node
from backend.agents.supervisor_agent import (
    supervisor_classify_node,
    supervisor_combine_validate_node,
)

AGENT_METADATA: List[Dict[str, Any]] = [
    {
        "id": "patient_interaction",
        "name": "Patient Interaction Agent",
        "role": "Front-Desk Intake & Query Understanding",
        "description": "Interacts with patients, understands user queries, extracts key entities (symptoms, duration, dates), and forwards requests to the Supervisor Agent.",
        "capabilities": ["Query understanding", "Entity extraction", "Requirement detection", "Context handoff"],
        "color": "#0284C7",
    },
    {
        "id": "symptom_info",
        "name": "Symptom Information Agent",
        "role": "Non-Diagnostic Symptom Guidance",
        "description": "Collects symptoms and duration, provides general health information, highlights emergency red flags, and never diagnoses or prescribes.",
        "capabilities": ["Symptom & duration collection", "General health guidance", "Red-flag screening", "Strict non-diagnostic guardrails"],
        "color": "#0EA5E9",
    },
    {
        "id": "medical_report",
        "name": "Medical Report Analysis Agent",
        "role": "PDF Lab Report Interpreter",
        "description": "Extracts text from uploaded PDF medical reports using PyPDF, explains terminology, highlights values outside reference ranges, and summarizes results.",
        "capabilities": ["PyPDF text extraction", "Reference-range comparison", "Medical term glossary", "Plain-language summaries"],
        "color": "#2563EB",
    },
    {
        "id": "appointment",
        "name": "Appointment Management Agent",
        "role": "Doctor Directory & Scheduling",
        "description": "Displays available doctors, books, reschedules, and cancels appointments, and maintains appointment history in the database.",
        "capabilities": ["Doctor discovery", "Slot conflict checking", "Book / Reschedule / Cancel", "History management"],
        "color": "#1D4ED8",
    },
    {
        "id": "health_education",
        "name": "Health Education Agent",
        "role": "Preventive Care & Lifestyle Coach",
        "description": "Provides evidence-informed information about nutrition, exercise, sleep, stress management, and preventive healthcare.",
        "capabilities": ["Nutrition guidance", "Exercise planning basics", "Sleep & stress hygiene", "Preventive screenings"],
        "color": "#0891B2",
    },
    {
        "id": "supervisor",
        "name": "Supervisor Agent",
        "role": "Orchestrator & Safety Validator",
        "description": "Coordinates all agents via LangGraph, classifies intent, assigns tasks, combines responses, and performs safety validation before output.",
        "capabilities": ["Intent classification", "Multi-agent routing", "Response synthesis", "Safety validation"],
        "color": "#1E3A8A",
    },
]

WORKFLOW_EDGES = [
    {"from": "Patient Query", "to": "Emergency Safety Gate"},
    {"from": "Emergency Safety Gate", "to": "India 112 Alert (Immediate Bypass)", "condition": "red_flag"},
    {"from": "Emergency Safety Gate", "to": "Patient Interaction Agent", "condition": "safe"},
    {"from": "Patient Interaction Agent", "to": "Supervisor Agent"},
    {"from": "Supervisor Agent", "to": "Symptom Information Agent", "condition": "symptom_info"},
    {"from": "Supervisor Agent", "to": "Medical Report Analysis Agent", "condition": "medical_report"},
    {"from": "Supervisor Agent", "to": "Appointment Management Agent", "condition": "appointment"},
    {"from": "Supervisor Agent", "to": "Health Education Agent", "condition": "health_education"},
    {"from": "Symptom Information Agent", "to": "Safety Validation"},
    {"from": "Medical Report Analysis Agent", "to": "Safety Validation"},
    {"from": "Appointment Management Agent", "to": "Safety Validation"},
    {"from": "Health Education Agent", "to": "Safety Validation"},
    {"from": "Safety Validation", "to": "Patient Dashboard"},
]


def build_healthcare_graph(db: Session):
    """Compile a LangGraph StateGraph bound to the request's SQLAlchemy session."""

    def emergency_check_node(state: HealthcareState) -> HealthcareState:
        t0 = time.perf_counter()
        query_parts = [state.get("user_query", "")]
        ctx = state.get("input_context") or {}
        if ctx.get("symptoms"):
            query_parts.append(" ".join(ctx["symptoms"]))
        if ctx.get("additional_notes"):
            query_parts.append(str(ctx["additional_notes"]))
        info = check_emergency_warning(" ".join(query_parts))
        elapsed_ms = (time.perf_counter() - t0) * 1000
        trace = list(state.get("workflow_trace") or [])
        if info:
            trace.append(
                make_trace_step(
                    len(trace) + 1,
                    "Emergency Safety Gate",
                    "Immediate Red-Flag Detection (Zero-LLM)",
                    "warning",
                    elapsed_ms,
                    f"CRITICAL: Detected {', '.join(info['categories'])}. Bypassing AI to show 112 immediately.",
                )
            )
            return {
                **state,
                "emergency_detected": True,
                "emergency_details": info,
                "workflow_trace": trace,
            }
        trace.append(
            make_trace_step(
                len(trace) + 1,
                "Emergency Safety Gate",
                "Immediate Red-Flag Check (Zero-LLM)",
                "success",
                elapsed_ms,
                "No emergency warning signs detected; proceeding to Patient Interaction Agent.",
            )
        )
        return {
            **state,
            "emergency_detected": False,
            "emergency_details": None,
            "workflow_trace": trace,
        }

    def emergency_bypass_node(state: HealthcareState) -> HealthcareState:
        t0 = time.perf_counter()
        info = state.get("emergency_details") or {}
        msg = format_emergency_message(info)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        trace = list(state.get("workflow_trace") or [])
        trace.append(
            make_trace_step(
                len(trace) + 1,
                "Supervisor Agent",
                "Emergency Bypass Alert (India 112)",
                "warning",
                elapsed_ms,
                "Delivered immediate emergency alert without waiting for LLM processing.",
            )
        )
        active = ["Emergency Safety Gate", "Supervisor Agent"]
        log_agent_activity(
            db,
            user_id=state.get("user_id"),
            session_id=state.get("session_id"),
            agent_name="Supervisor Agent",
            task_description="Immediate emergency bypass alert (India 112)",
            status="warning",
            processing_time_ms=elapsed_ms,
            is_demo_mode=False,
            input_summary=state.get("user_query", ""),
            output_summary=f"Emergency categories: {', '.join(info.get('categories', []))}",
        )
        return {
            **state,
            "intent": "emergency",
            "active_agents": active,
            "safety_validated": True,
            "safety_notes": [
                "Predefined emergency warning triggered immediately without LLM delay.",
                "Displayed India emergency helpline 112 and ambulance 108.",
                "No medical diagnosis or treatment instructions provided.",
            ],
            "final_response": msg,
            "workflow_trace": trace,
            "is_demo_mode": False,
        }

    def specialized_dispatch_node(state: HealthcareState) -> HealthcareState:
        """Execute all assigned specialized agents sequentially within LangGraph."""
        targets = state.get("target_agents") or []
        current = state
        dispatch_map = {
            "symptom_info": symptom_info_node,
            "medical_report": medical_report_node,
            "appointment": appointment_agent_node,
            "health_education": health_education_node,
        }
        for key in targets:
            fn = dispatch_map.get(key)
            if fn is not None:
                current = fn(current, db)
        return current

    def route_after_emergency(state: HealthcareState) -> str:
        return "emergency_bypass" if state.get("emergency_detected") else "patient_interaction"

    def route_after_supervisor(state: HealthcareState) -> str:
        return "specialized_dispatch" if state.get("target_agents") else "supervisor_combine_validate"

    graph = StateGraph(HealthcareState)
    graph.add_node("emergency_check", emergency_check_node)
    graph.add_node("emergency_bypass", emergency_bypass_node)
    graph.add_node("patient_interaction", lambda s: patient_interaction_node(s, db))
    graph.add_node("supervisor_classify", lambda s: supervisor_classify_node(s, db))
    graph.add_node("specialized_dispatch", specialized_dispatch_node)
    graph.add_node("supervisor_combine_validate", lambda s: supervisor_combine_validate_node(s, db))

    graph.add_edge(START, "emergency_check")
    graph.add_conditional_edges(
        "emergency_check",
        route_after_emergency,
        {
            "emergency_bypass": "emergency_bypass",
            "patient_interaction": "patient_interaction",
        },
    )
    graph.add_edge("emergency_bypass", END)
    graph.add_edge("patient_interaction", "supervisor_classify")
    graph.add_conditional_edges(
        "supervisor_classify",
        route_after_supervisor,
        {
            "specialized_dispatch": "specialized_dispatch",
            "supervisor_combine_validate": "supervisor_combine_validate",
        },
    )
    graph.add_edge("specialized_dispatch", "supervisor_combine_validate")
    graph.add_edge("supervisor_combine_validate", END)

    return graph.compile()


def run_healthcare_workflow(
    db: Session,
    *,
    user_id: int,
    user_name: str,
    session_id: str,
    user_query: str,
    input_context: Dict[str, Any] | None = None,
    conversation_history: List[Dict[str, str]] | None = None,
) -> Dict[str, Any]:
    """Execute the compiled LangGraph 6-agent workflow and return final structured state."""
    start = time.perf_counter()
    app = build_healthcare_graph(db)

    initial_state: HealthcareState = {
        "user_id": user_id,
        "user_name": user_name,
        "session_id": session_id,
        "user_query": user_query,
        "input_context": input_context or {},
        "conversation_history": conversation_history or [],
        "emergency_detected": False,
        "emergency_details": None,
        "agent_outputs": {},
        "active_agents": [],
        "workflow_trace": [],
        "is_demo_mode": is_demo_mode(),
        "db_actions": [],
        "errors": [],
    }

    result = app.invoke(initial_state)
    total_ms = round((time.perf_counter() - start) * 1000, 2)
    result["total_processing_ms"] = total_ms
    return result
