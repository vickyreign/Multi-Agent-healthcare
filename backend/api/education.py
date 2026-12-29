"""Health Education Centre routes."""
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.models.tables import User, HealthEducationArticle
from backend.schemas.schemas import HealthArticleOut, EducationAskRequest
from backend.utils.security import get_current_user
from backend.agents.graph import run_healthcare_workflow

router = APIRouter(prefix="/api/education", tags=["Health Education Centre"])


@router.get("/articles", response_model=List[HealthArticleOut])
def list_articles(
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(HealthEducationArticle)
    if category and category.lower() != "all":
        q = q.filter(HealthEducationArticle.category.ilike(category))
    if search:
        q = q.filter(
            HealthEducationArticle.title.ilike(f"%{search}%")
            | HealthEducationArticle.summary.ilike(f"%{search}%")
            | HealthEducationArticle.content.ilike(f"%{search}%")
        )
    return q.order_by(HealthEducationArticle.id.asc()).all()


@router.get("/articles/{article_id}", response_model=HealthArticleOut)
def get_article(article_id: int, db: Session = Depends(get_db)):
    article = db.query(HealthEducationArticle).filter(HealthEducationArticle.id == article_id).first()
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found.")
    return article


@router.post("/ask")
def ask_education_agent(
    payload: EducationAskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session_id = f"edu-{uuid.uuid4().hex[:10]}"
    result = run_healthcare_workflow(
        db,
        user_id=current_user.id,
        user_name=current_user.full_name,
        session_id=session_id,
        user_query=payload.question,
        input_context={"forced_intent": "health_education", "category": payload.category},
    )
    return {
        "question": payload.question,
        "response": result.get("final_response", ""),
        "emergency_triggered": bool(result.get("emergency_detected")),
        "emergency_info": result.get("emergency_details"),
        "is_demo_mode": bool(result.get("is_demo_mode", False)),
        "processing_time_ms": result.get("total_processing_ms", 0.0),
        "active_agents": result.get("active_agents", []),
        "workflow_trace": result.get("workflow_trace", []),
    }
