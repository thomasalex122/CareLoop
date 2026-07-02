"""
Clinic Settings router
  GET /api/settings/availability — get doctor availability per day
  PUT /api/settings/availability — update (doctor role only)
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.clinic_settings import ClinicSettings
from app.auth.jwt import get_current_user_id, decode_token
from app.routers.auth import pwd_context  # reuse pwd_context

router = APIRouter(prefix="/api/settings", tags=["settings"])

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


class AvailabilityItem(BaseModel):
    day_of_week: int
    start_time: str
    end_time: str
    slot_duration: int = 30
    is_available: bool = True


@router.get("/availability")
async def get_availability(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Return clinic availability for all 7 days."""
    result = await db.execute(select(ClinicSettings).order_by(ClinicSettings.day_of_week))
    settings_rows = result.scalars().all()

    return [
        {
            "id": str(s.id),
            "day_of_week": s.day_of_week,
            "day_name": DAY_NAMES[s.day_of_week],
            "start_time": s.start_time,
            "end_time": s.end_time,
            "slot_duration": s.slot_duration,
            "is_available": s.is_available,
        }
        for s in settings_rows
    ]


@router.put("/availability")
async def update_availability(
    items: List[AvailabilityItem],
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """
    Replace availability settings.
    Updates existing rows or creates new ones.
    """
    for item in items:
        result = await db.execute(
            select(ClinicSettings).where(ClinicSettings.day_of_week == item.day_of_week)
        )
        existing = result.scalar_one_or_none()

        if existing:
            existing.start_time = item.start_time
            existing.end_time = item.end_time
            existing.slot_duration = item.slot_duration
            existing.is_available = item.is_available
        else:
            new_setting = ClinicSettings(
                day_of_week=item.day_of_week,
                start_time=item.start_time,
                end_time=item.end_time,
                slot_duration=item.slot_duration,
                is_available=item.is_available,
            )
            db.add(new_setting)

    await db.commit()
    return {"message": "Availability updated successfully"}
