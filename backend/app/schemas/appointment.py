"""Appointment schemas."""

from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional
import uuid


class BookingRequest(BaseModel):
    name: str
    phone: str
    date_of_birth: Optional[date] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    date: date
    time_slot: str          # "10:00"
    reason: Optional[str] = None


class SlotResponse(BaseModel):
    time_slot: str
    is_available: bool


class AppointmentResponse(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    date: date
    time_slot: str
    reason: Optional[str] = None
    status: str
    created_at: datetime
    patient_name: Optional[str] = None
    patient_phone: Optional[str] = None
    care_link: Optional[str] = None   # careloop.app/p/{token}

    class Config:
        from_attributes = True


class AppointmentUpdate(BaseModel):
    status: Optional[str] = None      # cancelled | completed | no_show
