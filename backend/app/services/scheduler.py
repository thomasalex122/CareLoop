"""
CareLoop — APScheduler
Background scheduler that periodically checks for due follow-up messages
and marks them as sent (making them visible on the patient's care page).

In production you'd push to WhatsApp/SMS here. For the hackathon,
"sending" means setting sent_at — the care page polls and shows them.
"""

import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


def start_scheduler(app):
    """Start background jobs. Called on FastAPI startup."""

    @scheduler.scheduled_job(IntervalTrigger(seconds=10), id="check_followups")
    async def check_and_deliver_followups():
        """Every 5 minutes: find due messages and mark them delivered."""
        from app.database import AsyncSessionLocal
        from app.services.followup_service import get_due_messages, mark_message_sent
        from app.services.cognee_service import remember

        async with AsyncSessionLocal() as db:
            try:
                due_messages = await get_due_messages(db)
                for msg in due_messages:
                    await mark_message_sent(msg, db)
                    logger.info(f"Delivered message {msg.id} for patient {msg.patient_id}")
                    # Log delivery in Cognee
                    await remember(
                        {
                            "event": "followup_delivered",
                            "message_type": msg.message_type,
                            "day": "scheduled",
                        },
                        patient_id=str(msg.patient_id),
                    )
                if due_messages:
                    logger.info(f"Delivered {len(due_messages)} follow-up messages")
            except Exception as e:
                logger.error(f"Follow-up delivery check failed: {e}")

    @scheduler.scheduled_job(IntervalTrigger(hours=24), id="daily_improve")
    async def daily_cognee_improve():
        """Nightly: re-weight the Cognee knowledge graph."""
        from app.services.cognee_service import improve
        await improve()

    scheduler.start()
    logger.info("APScheduler started")


def stop_scheduler():
    """Graceful shutdown."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("APScheduler stopped")
