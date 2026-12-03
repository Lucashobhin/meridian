from datetime import date, datetime
from enum import Enum
from sqlalchemy import Boolean, Date, DateTime, Enum as SAEnum, ForeignKey, String, Text, UniqueConstraint, true
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class MilestoneStatus(str, Enum):
    PENDING = 'PENDING'
    COMPLETED = 'COMPLETED'


class Milestone(Base):
    __tablename__ = 'milestones'
    __table_args__ = (UniqueConstraint('agreement_id', 'code', name='uq_agreement_milestone'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    agreement_id: Mapped[int] = mapped_column(ForeignKey('agreements.id'), index=True)
    code: Mapped[str] = mapped_column(String(50))
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text)
    due_date: Mapped[date] = mapped_column(Date)
    is_required: Mapped[bool] = mapped_column(Boolean, server_default=true())
    status: Mapped[MilestoneStatus] = mapped_column(SAEnum(MilestoneStatus, name='milestone_status', native_enum=False, create_constraint=True, validate_strings=True), server_default='PENDING')
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_by: Mapped[int | None] = mapped_column(ForeignKey('users.id'))
    completion_note: Mapped[str | None] = mapped_column(Text)


class OnboardingEvidenceLink(Base):
    __tablename__ = 'onboarding_evidence_links'
    __table_args__ = (UniqueConstraint('milestone_id', name='uq_onboarding_evidence_milestone'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    milestone_id: Mapped[int] = mapped_column(ForeignKey('milestones.id'))
    task_id: Mapped[int] = mapped_column(ForeignKey('compliance_tasks.id'))
