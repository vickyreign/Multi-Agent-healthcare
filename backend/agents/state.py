"""Shared LangGraph state definition for the 6-agent healthcare workflow."""
from typing import Any, Dict, List, Optional, TypedDict


class HealthcareState(TypedDict, total=False):
    user_id: int
    user_name: str
    session_id: str
    user_query: str
    input_context: Dict[str, Any]
    conversation_history: List[Dict[str, str]]
    # Emergency handling (deterministic, zero-LLM)
    emergency_detected: bool
    emergency_details: Optional[Dict[str, Any]]
    # Agent 1: Patient Interaction Agent
    interaction_analysis: Dict[str, Any]
    # Agent 6: Supervisor Agent (routing)
    intent: str
    target_agents: List[str]
    supervisor_plan: str
    # Specialized Agent Outputs (Agents 2, 3, 4, 5)
    agent_outputs: Dict[str, Any]
    # Agent 6: Supervisor Agent (synthesis & safety validation)
    combined_response: str
    safety_validated: bool
    safety_notes: List[str]
    final_response: str
    # Telemetry & tracing
    active_agents: List[str]
    workflow_trace: List[Dict[str, Any]]
    is_demo_mode: bool
    total_processing_ms: float
    db_actions: List[Dict[str, Any]]
    errors: List[str]
