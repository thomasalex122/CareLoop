"""
Visits router — POST /api/visits
Two paths:
  1. prescription_image (UploadFile) → Gemini Vision OCR → staff confirms → save
  2. raw_notes (text fallback) → save directly

After saving: Cognee remember() + schedule follow-ups.
"""

import os
import aiofiles
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.visit import Visit
from app.models.patient import Patient
from app.models.appointment import Appointment
from app.schemas.visit import VisitResponse, ExtractedVisitData
from app.services import agent_service, cognee_service, followup_service
from app.auth.jwt import get_current_user_id

router = APIRouter(prefix="/api/visits", tags=["visits"])

UPLOAD_DIR = "uploads/prescriptions"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/extract-prescription", response_model=ExtractedVisitData)
async def extract_prescription_preview(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user_id),
):
    """
    Step 1: Staff uploads prescription photo.
    Returns extracted data for staff to review before confirming.
    Does NOT save to DB yet.
    """
    if file.content_type not in ["image/jpeg", "image/png", "image/webp"]:
        raise HTTPException(status_code=400, detail="Upload a JPEG, PNG, or WebP image")

    image_bytes = await file.read()
    extracted = await agent_service.extract_prescription(image_bytes, file.content_type)

    return ExtractedVisitData(**extracted)


@router.post("", response_model=VisitResponse)
async def create_visit(
    patient_id: str = Form(...),
    appointment_id: Optional[str] = Form(None),
    raw_notes: Optional[str] = Form(None),
    diagnosis: Optional[str] = Form(None),
    medications: Optional[str] = Form(None),      # JSON string
    tests_ordered: Optional[str] = Form(None),     # JSON string
    instructions: Optional[str] = Form(None),
    follow_up_date: Optional[str] = Form(None),    # YYYY-MM-DD
    prescription_image: Optional[UploadFile] = File(None),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    Step 2: Staff confirms and submits visit data.
    Saves visit, schedules follow-ups, and tells Cognee to remember it.
    """
    import json
    from datetime import date

    # Verify patient exists
    result = await db.execute(select(Patient).where(Patient.id == patient_id))
    patient = result.scalar_one_or_none()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Save prescription image if provided
    image_url = None
    if prescription_image and prescription_image.filename:
        ext = prescription_image.filename.split(".")[-1]
        filename = f"{patient_id}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}.{ext}"
        filepath = os.path.join(UPLOAD_DIR, filename)
        async with aiofiles.open(filepath, "wb") as f:
            content = await prescription_image.read()
            await f.write(content)
        image_url = f"/uploads/prescriptions/{filename}"

    # Parse JSONB fields
    meds = json.loads(medications) if medications else None
    tests = json.loads(tests_ordered) if tests_ordered else None
    fu_date = date.fromisoformat(follow_up_date) if follow_up_date else None

    visit = Visit(
        patient_id=patient_id,
        appointment_id=appointment_id,
        prescription_image_url=image_url,
        raw_notes=raw_notes,
        diagnosis=diagnosis,
        medications=meds,
        tests_ordered=tests,
        instructions=instructions,
        follow_up_date=fu_date,
    )
    db.add(visit)

    # Mark appointment completed
    if appointment_id:
        appt_result = await db.execute(
            select(Appointment).where(Appointment.id == appointment_id)
        )
        appt = appt_result.scalar_one_or_none()
        if appt:
            appt.status = "completed"

    await db.commit()
    await db.refresh(visit)

    # Cognee: remember the visit (fire-and-forget)
    import asyncio
    asyncio.create_task(
        cognee_service.remember(
            {
                "event": "visit_logged",
                "patient_name": patient.name,
                "diagnosis": diagnosis,
                "medications": meds,
                "tests_ordered": tests,
                "instructions": instructions,
                "follow_up_date": str(fu_date) if fu_date else None,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            patient_id=str(patient.id),
        )
    )

    # Schedule follow-up messages
    asyncio.create_task(
        followup_service.schedule_followups(visit, patient, db)
    )

    return visit


@router.get("/{patient_id}", response_model=list[VisitResponse])
async def get_patient_visits(
    patient_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Staff: get all visits for a patient."""
    result = await db.execute(
        select(Visit)
        .where(Visit.patient_id == patient_id)
        .order_by(Visit.created_at.desc())
    )
    return result.scalars().all()
