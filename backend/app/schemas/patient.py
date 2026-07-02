"""Patient schemas."""

from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional
import uuid


class PatientCreate(BaseModel):
    name: str
    phone: str
    date_of_birth: Optional[date] = None
    age: Optional[int] = None
    gender: Optional[str] = None


class PatientResponse(BaseModel):
    id: uuid.UUID
    name: str
    phone: str
    date_of_birth: Optional[date] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    access_token: str
    cognee_dataset: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class PatientSummary(BaseModel):
    id: uuid.UUID
    name: str
    phone: str
    age: Optional[int] = None
    gender: Optional[str] = None
    access_token: str
    created_at: datetime

    class Config:
        from_attributes = True


class VerifyRequest(BaseModel):
    """DOB (or last-4 phone) submitted through the patient verification gate."""
    value: str  # "1966-08-15" (ISO date) or "4567" (last-4 phone digits)
