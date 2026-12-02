from datetime import date, datetime
from enum import Enum

from sqlalchemy import CheckConstraint, Date, DateTime, Enum as SAEnum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class RequestStatus(str, Enum):
    OPEN = 'OPEN'
    ASSIGNED = 'ASSIGNED'
    IN_PROGRESS = 'IN_PROGRESS'
    RESOLVED = 'RESOLVED'
    CLOSED = 'CLOSED'


class RequestPriority(str, Enum):
    LOW = 'LOW'
    MEDIUM = 'MEDIUM'
    HIGH = 'HIGH'


class ServiceRequest(Base):
    __tablename__ = 'service_requests'
    __table_args__ = (
        CheckConstraint("(status = 'OPEN' AND assigned_to IS NULL AND due_date IS NULL) OR (status <> 'OPEN' AND assigned_to IS NOT NULL AND due_date IS NOT NULL)", name='ck_sr_assignment'),
        CheckConstraint("(status IN ('RESOLVED', 'CLOSED') AND resolution IS NOT NULL) OR (status NOT IN ('RESOLVED', 'CLOSED') AND resolution IS NULL)", name='ck_sr_resolution'),
        CheckConstraint("(status = 'CLOSED' AND closed_at IS NOT NULL) OR (status <> 'CLOSED' AND closed_at IS NULL)", name='ck_sr_closure'),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    agreement_service_id: Mapped[int] = mapped_column(ForeignKey('agreement_services.id'), index=True)
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text)
    priority: Mapped[RequestPriority] = mapped_column(SAEnum(RequestPriority, name='sr_priority', native_enum=False, create_constraint=True, validate_strings=True))
    status: Mapped[RequestStatus] = mapped_column(SAEnum(RequestStatus, name='sr_status', native_enum=False, create_constraint=True, validate_strings=True), server_default='OPEN', index=True)
    created_by: Mapped[int] = mapped_column(ForeignKey('users.id'))
    assigned_to: Mapped[int | None] = mapped_column(ForeignKey('users.id'))
    due_date: Mapped[date | None] = mapped_column(Date)
    resolution: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
