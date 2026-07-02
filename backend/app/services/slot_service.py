"""
CareLoop — Slot Service
Generates available appointment slots from clinic settings,
filtering out already-booked ones.
"""

from datetime import date, datetime, timedelta
from typing import List
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.clinic_settings import ClinicSettings
from app.models.appointment import Appointment


def _generate_time_slots(start: str, end: str, duration_minutes: int) -> List[str]:
    """Generate HH:MM slots between start and end times."""
    slots = []
    fmt = "%H:%M"
    current = datetime.strptime(start, fmt)
    end_dt = datetime.strptime(end, fmt)
    delta = timedelta(minutes=duration_minutes)

    while current + delta <= end_dt:
        slots.append(current.strftime(fmt))
        current += delta
    return slots


async def get_available_slots(target_date: date, db: AsyncSession) -> List[str]:
    """
    Return available time slots for a given date.
    Checks day-of-week settings and filters out booked appointments.
    """
    # day_of_week: 0=Monday ... 6=Sunday
    day_of_week = target_date.weekday()

    result = await db.execute(
        select(ClinicSettings).where(
            and_(
                ClinicSettings.day_of_week == day_of_week,
                ClinicSettings.is_available == True,
            )
        )
    )
    setting = result.scalar_one_or_none()

    if not setting:
        return []  # Clinic closed that day

    all_slots = _generate_time_slots(
        setting.start_time, setting.end_time, setting.slot_duration
    )

    # Get booked slots for that date
    booked_result = await db.execute(
        select(Appointment.time_slot).where(
            and_(
                Appointment.date == target_date,
                Appointment.status.in_(["booked", "completed"]),
            )
        )
    )
    booked = {row[0] for row in booked_result.fetchall()}

    return [s for s in all_slots if s not in booked]


async def seed_default_availability(db: AsyncSession):
    """
    Insert default Mon-Sat availability (9 AM - 5 PM, 30-min slots).
    Called once on startup if no settings exist.
    """
    result = await db.execute(select(ClinicSettings).limit(1))
    if result.scalar_one_or_none():
        return  # Already seeded

    defaults = [
        ClinicSettings(day_of_week=i, start_time="09:00", end_time="17:00",
                       slot_duration=30, is_available=(i < 6))  # Mon-Sat open
        for i in range(7)
    ]
    db.add_all(defaults)
    await db.commit()
