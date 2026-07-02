"""
CareLoop — FastAPI Application Entry Point
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import create_tables
from app.services.slot_service import seed_default_availability
from app.services.scheduler import start_scheduler, stop_scheduler
from app.database import AsyncSessionLocal

# Import all models so Base.metadata knows about them
import app.models  # noqa

# Routers
from app.routers import auth, appointments, visits, patients, patient_view
from app.routers import chat, insights, dashboard, clinic_settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup + shutdown lifecycle."""
    logger.info("🚀 CareLoop starting up...")

    # Create DB tables
    await create_tables()
    logger.info("✅ Database tables ready")

    # Seed default availability if empty
    async with AsyncSessionLocal() as db:
        await seed_default_availability(db)
    logger.info("✅ Clinic availability seeded")

    # Start APScheduler
    start_scheduler(app)
    logger.info("✅ Scheduler started")

    yield  # App is running

    # Shutdown
    stop_scheduler()
    logger.info("👋 CareLoop shutting down")


app = FastAPI(
    title="CareLoop API",
    description="AI follow-up agent for clinics — powered by Cognee persistent memory",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Static files (prescription image uploads) ───────────────────────────────
import os
os.makedirs("uploads/prescriptions", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# ── Routers ──────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(appointments.router)
app.include_router(visits.router)
app.include_router(patients.router)
app.include_router(patient_view.router)
app.include_router(chat.router)
app.include_router(insights.router)
app.include_router(dashboard.router)
app.include_router(clinic_settings.router)


@app.get("/", tags=["health"])
async def root():
    return {
        "app": settings.app_name,
        "status": "running",
        "docs": "/docs",
        "clinic": settings.clinic_name,
    }


@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok"}
