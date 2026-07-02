"""
Patient View router — public, no staff login required
  POST /api/patient-view/{token}/verify — DOB gate
  GET  /api/patient-view/{token}        — care page data
  POST /api/patient-reply/{token}       — patient sends a reply
"""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.patient import Patient
from app.models.message import Message
from app.models.visit import Visit
from app.schemas.patient import VerifyRequest
from app.schemas.message import ReplyRequest, MessageResponse
from app.services import cognee_service, agent_service
from app.auth.jwt import create_patient_session_token, decode_patient_session
from app.config import settings

router = APIRouter(tags=["patient-view"])

# In-memory attempt tracker (sufficient for hackathon; use Redis in prod)
_verify_attempts: dict[str, int] = {}
_verify_locked: set[str] = set()


@router.post("/api/patient-view/{token}/verify")
async def verify_patient(
    token: str,
    body: VerifyRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    DOB verification gate.
    Patient submits their date_of_birth (or last-4 phone digits).
    On match → issues short-lived patient session token.
    """
    if token in _verify_locked:
        raise HTTPException(
            status_code=423,
            detail="Too many failed attempts. This link is temporarily locked.",
        )

    result = await db.execute(select(Patient).where(Patient.access_token == token))
    patient = result.scalar_one_or_none()
    if not patient:
        raise HTTPException(status_code=404, detail="Care page not found")

    attempts = _verify_attempts.get(token, 0)

    # Verify based on configured field
    match = False
    if settings.verify_field == "date_of_birth":
        if patient.date_of_birth:
            match = str(patient.date_of_birth) == body.value.strip()
    else:  # phone_last4
        match = patient.phone[-4:] == body.value.strip()

    if not match:
        attempts += 1
        _verify_attempts[token] = attempts
        if attempts >= settings.verify_max_attempts:
            _verify_locked.add(token)
            raise HTTPException(
                status_code=423,
                detail=f"Too many failed attempts. Link locked.",
            )
        remaining = settings.verify_max_attempts - attempts
        raise HTTPException(
            status_code=401,
            detail=f"Incorrect. {remaining} attempt(s) remaining.",
        )

    # Success — clear attempts, issue session token
    _verify_attempts.pop(token, None)
    session_token = create_patient_session_token(str(patient.id))
    return {"session_token": session_token, "patient_name": patient.name}


@router.get("/api/patient-view/{token}")
async def get_care_page(
    token: str,
    session_token: str,   # passed as query param from frontend
    db: AsyncSession = Depends(get_db),
):
    """
    Return patient care page data (messages + visit info).
    Requires valid patient session token.
    """
    patient_id = decode_patient_session(session_token)

    result = await db.execute(select(Patient).where(Patient.id == patient_id))
    patient = result.scalar_one_or_none()
    if not patient or patient.access_token != token:
        raise HTTPException(status_code=403, detail="Access denied")

    # Get messages that have been sent (direction outbound, sent_at set) + all inbound
    msg_result = await db.execute(
        select(Message)
        .where(
            Message.patient_id == patient_id,
            (Message.sent_at != None) | (Message.direction == "inbound"),  # noqa
        )
        .order_by(Message.created_at.asc())
    )
    messages = msg_result.scalars().all()

    # Latest visit for instructions
    visit_result = await db.execute(
        select(Visit)
        .where(Visit.patient_id == patient_id)
        .order_by(Visit.created_at.desc())
        .limit(1)
    )
    latest_visit = visit_result.scalar_one_or_none()

    return {
        "patient": {
            "name": patient.name,
            "age": patient.age,
        },
        "latest_visit": {
            "diagnosis": latest_visit.diagnosis if latest_visit else None,
            "medications": latest_visit.medications if latest_visit else None,
            "tests_ordered": latest_visit.tests_ordered if latest_visit else None,
            "instructions": latest_visit.instructions if latest_visit else None,
            "follow_up_date": str(latest_visit.follow_up_date) if latest_visit and latest_visit.follow_up_date else None,
        } if latest_visit else None,
        "messages": [
            {
                "id": str(m.id),
                "direction": m.direction,
                "content": m.content,
                "message_type": m.message_type,
                "sentiment": m.sentiment,
                "created_at": str(m.sent_at or m.created_at),
            }
            for m in messages
        ],
    }


@router.post("/api/patient-reply/{token}")
async def patient_reply(
    token: str,
    body: ReplyRequest,
    session_token: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Patient submits a reply.
    → Gemini sentiment detection
    → Cognee remember()
    → Staff dashboard alert if needed
    → Returns auto-response
    """
    patient_id = decode_patient_session(session_token)

    result = await db.execute(select(Patient).where(Patient.id == patient_id))
    patient = result.scalar_one_or_none()
    if not patient or patient.access_token != token:
        raise HTTPException(status_code=403, detail="Access denied")

    # Detect sentiment
    sentiment_data = await agent_service.detect_sentiment(body.content)

    # Save inbound reply
    reply_msg = Message(
        patient_id=patient_id,
        direction="inbound",
        content=body.content,
        message_type="reply",
        sentiment=sentiment_data.get("sentiment"),
        severity=sentiment_data.get("severity"),
        is_read=False,
        sent_at=datetime.now(timezone.utc),
    )
    db.add(reply_msg)

    # Save auto-response as outbound
    auto_text = sentiment_data.get("auto_response", "Thank you for your reply!")
    auto_msg = Message(
        patient_id=patient_id,
        direction="outbound",
        content=auto_text,
        message_type="reply",
        sent_at=datetime.now(timezone.utc),
    )
    db.add(auto_msg)
    await db.commit()

    # Cognee: remember the reply
    import asyncio
    asyncio.create_task(
        cognee_service.remember(
            {
                "event": "patient_reply",
                "patient_name": patient.name,
                "reply": body.content,
                "sentiment": sentiment_data.get("sentiment"),
                "severity": sentiment_data.get("severity"),
                "is_side_effect": sentiment_data.get("is_side_effect"),
                "summary": sentiment_data.get("summary"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            patient_id=str(patient.id),
        )
    )

    return {
        "auto_response": auto_text,
        "sentiment": sentiment_data.get("sentiment"),
        "needs_staff_attention": sentiment_data.get("needs_staff_attention", False),
    }
