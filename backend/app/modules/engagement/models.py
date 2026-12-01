from datetime import date, datetime
from enum import Enum
from sqlalchemy import Boolean, Date, DateTime, Enum as SAEnum, ForeignKey, String, Text, false, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class CaseStatus(str, Enum):
    OPEN = 'OPEN'
    ASSIGNED = 'ASSIGNED'
    IN_PROGRESS = 'IN_PROGRESS'
    RESOLVED = 'RESOLVED'
    CLOSED = 'CLOSED'


class Priority(str, Enum):
    LOW = 'LOW'
    MEDIUM = 'MEDIUM'
    HIGH = 'HIGH'


class ParentCase(Base):
    __tablename__ = 'parent_cases'
    id: Mapped[int] = mapped_column(primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey('schools.id'), index=True)
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text)
    priority: Mapped[Priority] = mapped_column(SAEnum(Priority, name='parent_priority', native_enum=False, create_constraint=True, validate_strings=True))
    status: Mapped[CaseStatus] = mapped_column(SAEnum(CaseStatus, name='parent_status', native_enum=False, create_constraint=True, validate_strings=True), server_default='OPEN')
    created_by: Mapped[int] = mapped_column(ForeignKey('users.id'))
    assigned_to: Mapped[int | None] = mapped_column(ForeignKey('users.id'))
    escalated: Mapped[bool] = mapped_column(Boolean, server_default=false())
    escalation_reason: Mapped[str | None] = mapped_column(Text)
    resolution: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PTAMeeting(Base):
    __tablename__ = 'pta_meetings'
    id: Mapped[int] = mapped_column(primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey('schools.id'), index=True)
    title: Mapped[str] = mapped_column(String(150))
    meeting_date: Mapped[date] = mapped_column(Date)
    notes: Mapped[str] = mapped_column(Text)
    created_by: Mapped[int] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PTAAction(Base):
    __tablename__ = 'pta_actions'
    id: Mapped[int] = mapped_column(primary_key=True)
    meeting_id: Mapped[int] = mapped_column(ForeignKey('pta_meetings.id'), index=True)
    title: Mapped[str] = mapped_column(String(150))
    assigned_to: Mapped[int] = mapped_column(ForeignKey('users.id'))
    due_date: Mapped[date] = mapped_column(Date)
    completed: Mapped[bool] = mapped_column(Boolean, server_default=false())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
