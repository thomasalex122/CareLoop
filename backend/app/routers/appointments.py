"""
Appointments router
  GET  /api/slots/{date}   — public, returns available slots
  POST /api/book           — public, books appointment + creates patient
  GET  /api/appointments   — staff, today's appointments
  PUT  /api/appointments/{id} — staff, update status
"""

import secrets
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.database import get_db
from app.models.patient import Patient
from app.models.appointment import Appointment
from app.schemas.appointment import BookingRequest, AppointmentResponse, SlotResponse, AppointmentUpdate
from app.services.slot_service import get_available_slots
from app.services import cognee_service
from app.auth.jwt import get_current_user_id
from app.config import settings

router = APIRouter(tags=["appointments"])


@router.get("/api/slots/{target_date}", response_model=List[str])
async def get_slots(target_date: date, db: AsyncSession = Depends(get_db)):
    """Return available time slots for a date (public)."""
    slots = await get_available_slots(target_date, db)
    return slots


@router.post("/api/book", response_model=AppointmentResponse)
async def book_appointment(body: BookingRequest, db: AsyncSession = Depends(get_db)):
    """
    Public booking endpoint.
    Creates patient record (if new) + appointment.
    Returns appointment with the patient's care page link.
    """
    # Verify slot is still available
    available = await get_available_slots(body.date, db)
    if body.time_slot not in available:
        raise HTTPException(status_code=409, detail="This time slot is no longer available")

    # Create patient
    access_token = secrets.token_urlsafe(8)
    patient_dataset = f"patient_{access_token}"  # temp name, updated after insert

    patient = Patient(
        name=body.name,
        phone=body.phone,
        date_of_birth=body.date_of_birth,
        age=body.age,
        gender=body.gender,
        access_token=access_token,
    )
    db.add(patient)
    await db.flush()  # get patient.id

    patient.cognee_dataset = f"patient_{patient.id}"

    # Create appointment
    appointment = Appointment(
        patient_id=patient.id,
        date=body.date,
        time_slot=body.time_slot,
        reason=body.reason,
        status="booked",
    )
    db.add(appointment)
    await db.commit()
    await db.refresh(appointment)
    await db.refresh(patient)

    # Remember booking in Cognee (fire and forget)
    import asyncio
    asyncio.create_task(
        cognee_service.remember(
            {
                "event": "appointment_booked",
                "patient_name": patient.name,
                "age": patient.age,
                "date": str(body.date),
                "time_slot": body.time_slot,
                "reason": body.reason,
            },
            patient_id=str(patient.id),
        )
    )

    return AppointmentResponse(
        id=appointment.id,
        patient_id=patient.id,
        date=appointment.date,
        time_slot=appointment.time_slot,
        reason=appointment.reason,
        status=appointment.status,
        created_at=appointment.created_at,
        patient_name=patient.name,
        patient_phone=patient.phone,
        care_link=f"{settings.frontend_url}/p/{patient.access_token}",
    )


@router.get("/api/appointments", response_model=List[AppointmentResponse])
async def list_appointments(
    date_filter: Optional[date] = None,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Staff: list all appointments, optionally filtered by date."""
    query = select(Appointment, Patient).join(Patient, Appointment.patient_id == Patient.id)
    if date_filter:
        query = query.where(Appointment.date == date_filter)
    query = query.order_by(Appointment.date, Appointment.time_slot)

    result = await db.execute(query)
    rows = result.fetchall()

    appointments = []
    for appt, patient in rows:
        appointments.append(AppointmentResponse(
            id=appt.id,
            patient_id=appt.patient_id,
            date=appt.date,
            time_slot=appt.time_slot,
            reason=appt.reason,
            status=appt.status,
            created_at=appt.created_at,
            patient_name=patient.name,
            patient_phone=patient.phone,
            care_link=f"{settings.frontend_url}/p/{patient.access_token}",
        ))
    return appointments


@router.put("/api/appointments/{appointment_id}")
async def update_appointment(
    appointment_id: str,
    body: AppointmentUpdate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Staff: update appointment status."""
    result = await db.execute(
        select(Appointment).where(Appointment.id == appointment_id)
    )
    appt = result.scalar_one_or_none()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")

    if body.status:
        appt.status = body.status
    await db.commit()
    return {"message": "Updated", "status": appt.status}
