"""
Insights router — GET /api/insights
Cross-patient patterns from Cognee knowledge graph + Gemini synthesis.
"""

import json
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.patient import Patient
from app.models.visit import Visit
from app.models.message import Message
from app.services import cognee_service, agent_service
from app.auth.jwt import get_current_user_id

router = APIRouter(prefix="/api/insights", tags=["insights"])


@router.get("")
async def get_insights(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    Generate cross-patient insights.
    1. Recall patterns from ALL Cognee datasets
    2. Gemini synthesizes actionable insights
    3. Also return basic DB-level stats
    """
    # Raw Cognee cross-patient recall
    raw_patterns = await cognee_service.recall_insights()

    # Gemini formats insights into structured cards
    insights_json = await agent_service.generate_insights_summary(raw_patterns)
    try:
        insights = json.loads(insights_json)
    except Exception:
        insights = []

    # DB-level stats (fallback/supplement)
    total_patients = (await db.execute(select(func.count(Patient.id)))).scalar() or 0
    total_visits = (await db.execute(select(func.count(Visit.id)))).scalar() or 0
    total_replies = (await db.execute(
        select(func.count(Message.id)).where(Message.direction == "inbound")
    )).scalar() or 0
    negative_replies = (await db.execute(
        select(func.count(Message.id)).where(
            Message.direction == "inbound",
            Message.sentiment == "negative",
        )
    )).scalar() or 0

    # Top diagnoses
    diag_result = await db.execute(
        select(Visit.diagnosis, func.count(Visit.id).label("count"))
        .where(Visit.diagnosis != None)  # noqa
        .group_by(Visit.diagnosis)
        .order_by(func.count(Visit.id).desc())
        .limit(5)
    )
    top_diagnoses = [{"diagnosis": row[0], "count": row[1]} for row in diag_result.fetchall()]

    return {
        "insights": insights,
        "stats": {
            "total_patients": total_patients,
            "total_visits": total_visits,
            "total_replies": total_replies,
            "negative_reply_rate": round(negative_replies / max(total_replies, 1) * 100, 1),
        },
        "top_diagnoses": top_diagnoses,
    }


@router.post("/improve")
async def trigger_improve(user_id: str = Depends(get_current_user_id)):
    """Manually trigger Cognee improve() to re-weight the knowledge graph."""
    success = await cognee_service.improve()
    return {"success": success, "message": "Knowledge graph re-weighted" if success else "improve() failed"}
