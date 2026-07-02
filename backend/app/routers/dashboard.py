"""
Dashboard router — staff overview
  GET /api/dashboard/stats     — today's metrics
  GET /api/dashboard/alerts    — patients needing attention
  GET /api/dashboard/followups — follow-ups due today
"""

from datetime import date, datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.database import get_db
from app.models.patient import Patient
from app.models.appointment import Appointment
from app.models.message import Message
from app.models.visit import Visit
from app.auth.jwt import get_current_user_id

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats")
async def get_stats(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Today's clinic overview metrics."""
    today = date.today()

    # Today's appointments
    appt_result = await db.execute(
        select(func.count(Appointment.id)).where(Appointment.date == today)
    )
    todays_appointments = appt_result.scalar() or 0

    # Completed today
    completed_result = await db.execute(
        select(func.count(Appointment.id)).where(
            and_(Appointment.date == today, Appointment.status == "completed")
        )
    )
    completed_today = completed_result.scalar() or 0

    # Total patients
    total_result = await db.execute(select(func.count(Patient.id)))
    total_patients = total_result.scalar() or 0

    # Unread alerts (negative/high severity replies)
    alert_result = await db.execute(
        select(func.count(Message.id)).where(
            and_(
                Message.direction == "inbound",
                Message.is_read == False,  # noqa
                Message.severity.in_(["medium", "high"]),
            )
        )
    )
    unread_alerts = alert_result.scalar() or 0

    # Follow-ups due today
    now = datetime.now(timezone.utc)
    followup_result = await db.execute(
        select(func.count(Message.id)).where(
            and_(
                Message.direction == "outbound",
                Message.scheduled_for <= now,
                Message.sent_at == None,  # noqa
            )
        )
    )
    followups_due = followup_result.scalar() or 0

    # Pending replies (unread inbound)
    pending_result = await db.execute(
        select(func.count(Message.id)).where(
            and_(Message.direction == "inbound", Message.is_read == False)  # noqa
        )
    )
    pending_replies = pending_result.scalar() or 0

    return {
        "todays_appointments": todays_appointments,
        "completed_today": completed_today,
        "total_patients": total_patients,
        "unread_alerts": unread_alerts,
        "followups_due": followups_due,
        "pending_replies": pending_replies,
    }


@router.get("/alerts")
async def get_alerts(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Patients with unread negative/medium-high replies needing attention."""
    result = await db.execute(
        select(Message, Patient)
        .join(Patient, Message.patient_id == Patient.id)
        .where(
            and_(
                Message.direction == "inbound",
                Message.is_read == False,  # noqa
                Message.severity.in_(["medium", "high"]),
            )
        )
        .order_by(Message.created_at.desc())
        .limit(20)
    )
    rows = result.fetchall()

    alerts = []
    for msg, patient in rows:
        alerts.append({
            "message_id": str(msg.id),
            "patient_id": str(patient.id),
            "patient_name": patient.name,
            "content": msg.content[:200],
            "sentiment": msg.sentiment,
            "severity": msg.severity,
            "created_at": str(msg.created_at),
        })
    return alerts


@router.get("/followups")
async def get_todays_followups(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Follow-up messages scheduled for today (sent or pending)."""
    today = date.today()
    result = await db.execute(
        select(Message, Patient)
        .join(Patient, Message.patient_id == Patient.id)
        .where(
            and_(
                Message.direction == "outbound",
                func.date(Message.scheduled_for) == today,
            )
        )
        .order_by(Message.scheduled_for.asc())
    )
    rows = result.fetchall()

    return [
        {
            "message_id": str(msg.id),
            "patient_id": str(patient.id),
            "patient_name": patient.name,
            "message_type": msg.message_type,
            "content": msg.content[:150],
            "scheduled_for": str(msg.scheduled_for),
            "sent": msg.sent_at is not None,
        }
        for msg, patient in rows
    ]


@router.post("/alerts/{message_id}/read")
async def mark_alert_read(
    message_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Mark an alert message as read."""
    result = await db.execute(select(Message).where(Message.id == message_id))
    msg = result.scalar_one_or_none()
    if msg:
        msg.is_read = True
        await db.commit()
    return {"ok": True}
