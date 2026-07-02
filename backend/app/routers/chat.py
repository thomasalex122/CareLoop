"""
Chat router — POST /api/chat
Staff asks the AI agent a question.
Cognee recall() provides context → Gemini generates answer.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.patient import Patient
from app.schemas.message import ChatRequest, ChatResponse
from app.services import cognee_service, agent_service
from app.auth.jwt import get_current_user_id

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    Staff agent chat.
    1. If patient_id provided → recall from that patient's dataset
    2. Otherwise → recall across all patients
    3. Gemini synthesizes an answer from recalled context
    """
    patient_name = None

    if body.patient_id:
        result = await db.execute(
            select(Patient).where(Patient.id == body.patient_id)
        )
        patient = result.scalar_one_or_none()
        if patient:
            patient_name = patient.name

    # Recall context from Cognee
    context = await cognee_service.recall(
        body.question,
        patient_id=body.patient_id,
    )

    # Generate answer
    answer = await agent_service.agent_chat(
        question=body.question,
        context=context,
        patient_name=patient_name,
    )

    return ChatResponse(answer=answer, sources=None)
