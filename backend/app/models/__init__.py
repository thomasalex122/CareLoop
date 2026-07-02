"""Models package — imports all ORM models so Base.metadata is complete."""

from app.models.user import User
from app.models.clinic_settings import ClinicSettings
from app.models.patient import Patient
from app.models.appointment import Appointment
from app.models.visit import Visit
from app.models.message import Message

__all__ = ["User", "ClinicSettings", "Patient", "Appointment", "Visit", "Message"]
