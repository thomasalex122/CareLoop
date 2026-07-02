"""
CareLoop — Follow-up Service
Schedules and creates the automated post-visit message sequence:
  Day 0  — Post-visit instructions
  Day 3  — Medication check-in
  Day 7  — Blood test reminder
  Day 12 — Follow-up appointment reminder
"""

from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.message import Message
from app.models.visit import Visit
from app.models.patient import Patient
from app.services import agent_service, cognee_service
import logging

logger = logging.getLogger(__name__)

FOLLOWUP_SCHEDULE = [
    {"day": 0, "type": "instruction"},
    {"day": 3, "type": "check_in"},
    {"day": 7, "type": "reminder"},
    {"day": 12, "type": "reminder"},
]


async def schedule_followups(visit: Visit, patient: Patient, db: AsyncSession):
    """
    Create the follow-up message sequence for a visit.
    Messages are stored with scheduled_for timestamps — the scheduler
    picks them up and marks them sent.
    """
    visit_context = {
        "diagnosis": visit.diagnosis,
        "medications": visit.medications or [],
        "tests_ordered": visit.tests_ordered or [],
        "follow_up_date": str(visit.follow_up_date) if visit.follow_up_date else None,
    }

    now = datetime.now(timezone.utc)
    messages_to_create = []

    for item in FOLLOWUP_SCHEDULE:
        scheduled_at = now + timedelta(days=item["day"])

        try:
            content = await agent_service.generate_followup_message(
                message_type=item["type"],
                patient_name=patient.name,
                context=visit_context,
            )
        except Exception as e:
            logger.warning(f"Could not generate message for day {item['day']}: {e}")
            content = f"Hi {patient.name}, checking in from the clinic."

        msg = Message(
            patient_id=patient.id,
            visit_id=visit.id,
            direction="outbound",
            content=content,
            message_type=item["type"],
            scheduled_for=scheduled_at,
        )
        messages_to_create.append(msg)

    db.add_all(messages_to_create)
    await db.commit()
    logger.info(f"Scheduled {len(messages_to_create)} follow-ups for patient {patient.id}")

    # Remember the scheduled follow-ups in Cognee
    await cognee_service.remember(
        {
            "event": "follow_ups_scheduled",
            "patient_name": patient.name,
            "visit_date": str(now.date()),
            "messages_count": len(messages_to_create),
        },
        patient_id=str(patient.id),
    )


async def get_due_messages(db: AsyncSession) -> list[Message]:
    """Return all outbound messages that are due and not yet sent."""
    now = datetime.now(timezone.utc)
    result = await db.execute(
        select(Message).where(
            Message.direction == "outbound",
            Message.scheduled_for <= now,
            Message.sent_at == None,  # noqa
        )
    )
    return result.scalars().all()


async def mark_message_sent(message: Message, db: AsyncSession):
    """Mark a message as sent."""
    message.sent_at = datetime.now(timezone.utc)
    await db.commit()
