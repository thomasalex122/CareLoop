"""Visit schemas."""

from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional, List
import uuid


class MedicationItem(BaseModel):
    name: str
    dose: Optional[str] = None
    frequency: Optional[str] = None


class ExtractedVisitData(BaseModel):
    """What Gemini Vision returns after processing a prescription photo."""
    diagnosis: Optional[str] = None
    medications: Optional[List[MedicationItem]] = None
    tests_ordered: Optional[List[str]] = None
    instructions: Optional[str] = None
    follow_up_date: Optional[date] = None


class VisitCreate(BaseModel):
    """Staff submits confirmed visit data (after optional OCR edit)."""
    patient_id: uuid.UUID
    appointment_id: Optional[uuid.UUID] = None
    prescription_image_url: Optional[str] = None
    raw_notes: Optional[str] = None
    # Confirmed fields (staff edits before submit)
    diagnosis: Optional[str] = None
    medications: Optional[List[MedicationItem]] = None
    tests_ordered: Optional[List[str]] = None
    instructions: Optional[str] = None
    follow_up_date: Optional[date] = None


class VisitResponse(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    appointment_id: Optional[uuid.UUID] = None
    prescription_image_url: Optional[str] = None
    diagnosis: Optional[str] = None
    medications: Optional[list] = None
    tests_ordered: Optional[list] = None
    instructions: Optional[str] = None
    follow_up_date: Optional[date] = None
    created_at: datetime

    class Config:
        from_attributes = True
