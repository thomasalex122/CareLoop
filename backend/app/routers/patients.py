"""
Patients router
  GET /api/patients          — list all patients
  GET /api/patients/{id}     — patient detail + full timeline
  GET /api/patients/{id}/graph — knowledge graph data
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.patient import Patient
from app.models.appointment import Appointment
from app.models.visit import Visit
from app.models.message import Message
from app.schemas.patient import PatientResponse, PatientSummary
from app.services import cognee_service
from app.auth.jwt import get_current_user_id

router = APIRouter(prefix="/api/patients", tags=["patients"])


@router.get("", response_model=List[PatientSummary])
async def list_patients(
    search: Optional[str] = None,
    filter: Optional[str] = None,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """List all patients, optionally filtered by name or phone."""
    query = select(Patient).order_by(Patient.created_at.desc())
    if search:
        query = query.where(
            Patient.name.ilike(f"%{search}%") | Patient.phone.ilike(f"%{search}%")
        )
    if filter == "today":
        from datetime import date
        today = date.today()
        query = query.join(Appointment).where(func.date(Appointment.date) == today).distinct()
        
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{patient_id}")
async def get_patient(
    patient_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    Full patient detail: profile + timeline (appointments, visits, messages)
    + AI summary from Cognee.
    """
    result = await db.execute(select(Patient).where(Patient.id == patient_id))
    patient = result.scalar_one_or_none()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Appointments
    appt_result = await db.execute(
        select(Appointment)
        .where(Appointment.patient_id == patient_id)
        .order_by(Appointment.date.desc())
    )
    appointments = appt_result.scalars().all()

    # Visits
    visit_result = await db.execute(
        select(Visit)
        .where(Visit.patient_id == patient_id)
        .order_by(Visit.created_at.desc())
    )
    visits = visit_result.scalars().all()

    # Messages
    msg_result = await db.execute(
        select(Message)
        .where(Message.patient_id == patient_id)
        .order_by(Message.created_at.asc())
    )
    messages = msg_result.scalars().all()

    # Cognee: recall patient summary
    cognee_summary = await cognee_service.recall(
        f"Summarize the complete medical history, compliance, and current status of patient {patient.name}",
        patient_id=patient_id,
    )

    # Build timeline
    timeline = []
    for appt in appointments:
        timeline.append({
            "date": str(appt.date),
            "type": "appointment",
            "status": appt.status,
            "detail": appt.reason or "Visit",
        })
    for visit in visits:
        timeline.append({
            "date": str(visit.created_at.date()),
            "type": "visit",
            "diagnosis": visit.diagnosis,
            "medications": visit.medications,
            "tests_ordered": visit.tests_ordered,
        })
    for msg in messages:
        if msg.sent_at or msg.direction == "inbound":
            timeline.append({
                "date": str((msg.sent_at or msg.created_at).date()),
                "type": "message",
                "direction": msg.direction,
                "message_type": msg.message_type,
                "content": msg.content[:200],
                "sentiment": msg.sentiment,
            })

    timeline.sort(key=lambda x: x["date"])

    return {
        "patient": {
            "id": str(patient.id),
            "name": patient.name,
            "phone": patient.phone,
            "age": patient.age,
            "gender": patient.gender,
            "date_of_birth": str(patient.date_of_birth) if patient.date_of_birth else None,
            "access_token": patient.access_token,
            "created_at": str(patient.created_at),
        },
        "timeline": timeline,
        "cognee_summary": cognee_summary,
        "stats": {
            "total_appointments": len(appointments),
            "total_visits": len(visits),
            "messages_sent": sum(1 for m in messages if m.direction == "outbound" and m.sent_at),
            "replies_received": sum(1 for m in messages if m.direction == "inbound"),
            "unread_alerts": sum(1 for m in messages if not m.is_read and m.severity in ["medium", "high"]),
        },
    }


@router.get("/{patient_id}/graph")
async def get_patient_graph(
    patient_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    Return knowledge graph data for d3.js visualization.
    Recalls graph structure from Cognee for a patient.
    """
    result = await db.execute(select(Patient).where(Patient.id == patient_id))
    patient = result.scalar_one_or_none()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Build a simple graph from DB data (Cognee graph data as supplement)
    visit_result = await db.execute(
        select(Visit).where(Visit.patient_id == patient_id)
    )
    visits = visit_result.scalars().all()

    nodes = [{"id": "patient", "label": patient.name, "type": "patient", "size": 20}]
    links = []

    for i, visit in enumerate(visits):
        visit_node = {"id": f"visit_{i}", "label": str(visit.created_at.date()), "type": "visit", "size": 12}
        nodes.append(visit_node)
        links.append({"source": "patient", "target": f"visit_{i}"})

        if visit.diagnosis:
            diag_id = f"diag_{i}"
            nodes.append({"id": diag_id, "label": visit.diagnosis, "type": "diagnosis", "size": 14})
            links.append({"source": f"visit_{i}", "target": diag_id})

        for j, med in enumerate(visit.medications or []):
            med_id = f"med_{i}_{j}"
            nodes.append({"id": med_id, "label": med.get("name", "Med"), "type": "medication", "size": 10})
            links.append({"source": f"visit_{i}", "target": med_id})

        for j, test in enumerate(visit.tests_ordered or []):
            test_id = f"test_{i}_{j}"
            nodes.append({"id": test_id, "label": test, "type": "test", "size": 10})
            links.append({"source": f"visit_{i}", "target": test_id})

    return {"nodes": nodes, "links": links}
