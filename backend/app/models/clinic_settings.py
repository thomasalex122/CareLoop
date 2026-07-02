"""ClinicSettings ORM model — doctor availability per day."""

import uuid
from sqlalchemy import Integer, String, Boolean, func, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
from app.database import Base


class ClinicSettings(Base):
    __tablename__ = "clinic_settings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)
    # 0=Monday, 6=Sunday
    start_time: Mapped[str] = mapped_column(String, nullable=False)  # "09:00"
    end_time: Mapped[str] = mapped_column(String, nullable=False)    # "17:00"
    slot_duration: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    is_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
