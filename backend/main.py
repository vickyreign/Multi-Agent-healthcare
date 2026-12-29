"""Main FastAPI entry point for the Multi-Agent AI Healthcare Assistance System."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.database.session import init_db, SessionLocal
from backend.database.seed import seed_database
from backend.agents.llm import is_demo_mode

from backend.api import (
    auth,
    profile,
    chat,
    symptoms,
    reports,
    appointments,
    education,
    agents,
    admin,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "A six-agent LangGraph-powered healthcare assistance platform featuring FastAPI, "
        "SQLAlchemy ORM, JWT security, PyPDF medical report analysis, appointment management, "
        "instant India 112 emergency warning checks, and Google Gemini integration (with Demo Mode)."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(chat.router)
app.include_router(symptoms.router)
app.include_router(reports.router)
app.include_router(appointments.router)
app.include_router(education.router)
app.include_router(agents.router)
app.include_router(admin.router)


@app.get("/", tags=["System"])
def root():
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "mode": "demo" if is_demo_mode() else "gemini_live",
        "emergency_number_india": settings.EMERGENCY_NUMBER,
        "docs": "/docs",
    }


@app.get("/api/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "database": "connected",
        "mode": "demo" if is_demo_mode() else "gemini_live",
        "gemini_model": settings.GEMINI_MODEL,
        "agents_count": 6,
    }
