"""Multi-Agent Monitoring Dashboard API routes."""
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.models.tables import User, AgentActivityLog
from backend.schemas.schemas import AgentLogOut
from backend.utils.security import get_current_user
from backend.agents.graph import AGENT_METADATA, WORKFLOW_EDGES
from backend.agents.llm import is_demo_mode

router = APIRouter(prefix="/api/agents", tags=["Multi-Agent Monitoring"])


@router.get("/status")
def get_agents_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(AgentActivityLog)
    if current_user.role != "admin":
        q = q.filter((AgentActivityLog.user_id == current_user.id) | (AgentActivityLog.user_id.is_(None)))
    logs = q.order_by(AgentActivityLog.created_at.desc()).all()

    agents_out = []
    for meta in AGENT_METADATA:
        agent_logs = [l for l in logs if l.agent_name == meta["name"]]
        total = len(agent_logs)
        success_count = sum(1 for l in agent_logs if l.status == "success")
        warning_count = sum(1 for l in agent_logs if l.status == "warning")
        failed_count = sum(1 for l in agent_logs if l.status == "failed")
        avg_ms = round(sum(l.processing_time_ms for l in agent_logs) / total, 2) if total else 0.0
        latest = agent_logs[0] if agent_logs else None

        agents_out.append(
            {
                **meta,
                "status": "online",
                "current_task": latest.task_description if latest else "Standby — Ready for queries",
                "last_run_at": latest.created_at.isoformat() if latest else None,
                "total_tasks": total,
                "successful_tasks": success_count,
                "warning_tasks": warning_count,
                "failed_tasks": failed_count,
                "avg_processing_ms": avg_ms,
                "success_rate": round(((success_count + warning_count) / total) * 100, 1) if total else 100.0,
            }
        )

    total_all = len(logs)
    total_success = sum(1 for l in logs if l.status == "success")
    total_failed = sum(1 for l in logs if l.status == "failed")
    total_warnings = sum(1 for l in logs if l.status == "warning")
    avg_all_ms = round(sum(l.processing_time_ms for l in logs) / total_all, 2) if total_all else 0.0

    return {
        "agents": agents_out,
        "workflow_edges": WORKFLOW_EDGES,
        "summary": {
            "total_agents": len(AGENT_METADATA),
            "online_agents": len(AGENT_METADATA),
            "total_executions": total_all,
            "successful_executions": total_success,
            "warning_executions": total_warnings,
            "failed_executions": total_failed,
            "avg_processing_ms": avg_all_ms,
            "is_demo_mode": is_demo_mode(),
        },
    }


@router.get("/logs", response_model=List[AgentLogOut])
def get_agent_logs(
    agent_name: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(AgentActivityLog)
    if current_user.role != "admin":
        q = q.filter((AgentActivityLog.user_id == current_user.id) | (AgentActivityLog.user_id.is_(None)))
    if agent_name and agent_name != "all":
        q = q.filter(AgentActivityLog.agent_name == agent_name)
    if status_filter and status_filter != "all":
        q = q.filter(AgentActivityLog.status == status_filter)
    return q.order_by(AgentActivityLog.created_at.desc()).limit(limit).all()


@router.get("/metrics")
def get_agent_metrics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(AgentActivityLog)
    if current_user.role != "admin":
        q = q.filter((AgentActivityLog.user_id == current_user.id) | (AgentActivityLog.user_id.is_(None)))
    logs = q.order_by(AgentActivityLog.created_at.desc()).limit(300).all()

    by_agent = {}
    for meta in AGENT_METADATA:
        by_agent[meta["name"]] = {"agent": meta["name"].replace(" Agent", ""), "full_name": meta["name"], "count": 0, "avg_ms": 0.0, "total_ms": 0.0, "failed": 0}

    for l in logs:
        bucket = by_agent.setdefault(
            l.agent_name,
            {"agent": l.agent_name.replace(" Agent", ""), "full_name": l.agent_name, "count": 0, "avg_ms": 0.0, "total_ms": 0.0, "failed": 0},
        )
        bucket["count"] += 1
        bucket["total_ms"] += l.processing_time_ms
        if l.status == "failed":
            bucket["failed"] += 1

    latency_chart = []
    for item in by_agent.values():
        item["avg_ms"] = round(item["total_ms"] / item["count"], 2) if item["count"] else 0.0
        latency_chart.append(item)

    status_breakdown = [
        {"name": "Success", "value": sum(1 for l in logs if l.status == "success")},
        {"name": "Warning / Safety Alert", "value": sum(1 for l in logs if l.status == "warning")},
        {"name": "Failed", "value": sum(1 for l in logs if l.status == "failed")},
    ]

    return {
        "agent_performance": latency_chart,
        "status_breakdown": status_breakdown,
    }
