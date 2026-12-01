from datetime import date, datetime
from enum import Enum
from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, Enum as SAEnum, ForeignKey, LargeBinary, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class TaskStatus(str, Enum):
    PENDING = 'PENDING'
    IN_PROGRESS = 'IN_PROGRESS'
    UNDER_REVIEW = 'UNDER_REVIEW'
    COMPLETED = 'COMPLETED'


class EvidenceStatus(str, Enum):
    PENDING = 'PENDING'
    APPROVED = 'APPROVED'
    REJECTED = 'REJECTED'


class ComplianceTask(Base):
    __tablename__ = 'compliance_tasks'
    id: Mapped[int] = mapped_column(primary_key=True)
    agreement_service_id: Mapped[int] = mapped_column(ForeignKey('agreement_services.id'), index=True)
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text)
    assigned_to: Mapped[int] = mapped_column(ForeignKey('users.id'))
    due_date: Mapped[date] = mapped_column(Date, index=True)
    requires_evidence: Mapped[bool] = mapped_column(Boolean)
    status: Mapped[TaskStatus] = mapped_column(SAEnum(TaskStatus, name='compliance_status', native_enum=False, create_constraint=True, validate_strings=True), server_default='PENDING')
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Evidence(Base):
    __tablename__ = 'evidence'
    __table_args__ = (CheckConstraint('size_bytes > 0 AND size_bytes <= 2097152', name='ck_evidence_size'), CheckConstraint("status != 'REJECTED' OR (review_reason IS NOT NULL AND length(trim(review_reason)) > 0)", name='ck_evidence_rejection_reason'))
    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey('compliance_tasks.id'), index=True)
    uploaded_by: Mapped[int] = mapped_column(ForeignKey('users.id'))
    original_filename: Mapped[str] = mapped_column(String(200))
    content_type: Mapped[str] = mapped_column(String(100))
    content: Mapped[bytes] = mapped_column(LargeBinary, deferred=True)
    size_bytes: Mapped[int]
    status: Mapped[EvidenceStatus] = mapped_column(SAEnum(EvidenceStatus, name='evidence_status', native_enum=False, create_constraint=True, validate_strings=True), server_default='PENDING')
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey('users.id'))
    review_reason: Mapped[str | None] = mapped_column(Text)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
