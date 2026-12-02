from datetime import date, datetime
from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class LaunchMilestone(Base):
    __tablename__ = 'launch_milestones'
    __table_args__ = (
        CheckConstraint("status IN ('NOT_STARTED','IN_PROGRESS','BLOCKED','COMPLETED')", name='ck_launch_status'),
        CheckConstraint("(status = 'BLOCKED' AND length(trim(blocker)) > 0) OR (status <> 'BLOCKED' AND blocker = '')", name='ck_launch_blocker'),
        CheckConstraint("(status = 'COMPLETED' AND completed_at IS NOT NULL AND completed_by IS NOT NULL AND length(trim(progress_note)) > 0) OR (status <> 'COMPLETED' AND completed_at IS NULL AND completed_by IS NULL)", name='ck_launch_completion'),
        CheckConstraint('version >= 1', name='ck_launch_version'),
        CheckConstraint("NOT requires_evidence OR status <> 'COMPLETED' OR evidence_task_id IS NOT NULL", name='ck_launch_evidence'),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    agreement_service_id: Mapped[int] = mapped_column(ForeignKey('agreement_services.id'), index=True)
    title: Mapped[str] = mapped_column(String(150))
    phase: Mapped[str] = mapped_column(String(100))
    guidance: Mapped[str] = mapped_column(Text)
    owner_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    coordinator_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    due_date: Mapped[date] = mapped_column(Date)
    is_required: Mapped[bool] = mapped_column(Boolean)
    requires_evidence: Mapped[bool] = mapped_column(Boolean)
    evidence_requirement: Mapped[str] = mapped_column(Text)
    evidence_task_id: Mapped[int | None] = mapped_column(ForeignKey('compliance_tasks.id'), unique=True)
    status: Mapped[str] = mapped_column(String(20), server_default='NOT_STARTED')
    blocker: Mapped[str] = mapped_column(Text, server_default='')
    progress_note: Mapped[str] = mapped_column(Text, server_default='')
    version: Mapped[int] = mapped_column(Integer, server_default='1')
    created_by: Mapped[int] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_by: Mapped[int | None] = mapped_column(ForeignKey('users.id'))


class LaunchDependency(Base):
    __tablename__ = 'launch_dependencies'
    __table_args__ = (UniqueConstraint('milestone_id','prerequisite_id', name='uq_launch_dependency'), CheckConstraint('milestone_id <> prerequisite_id',name='ck_launch_dependency_self'))
    id: Mapped[int] = mapped_column(primary_key=True)
    milestone_id: Mapped[int] = mapped_column(ForeignKey('launch_milestones.id'), index=True)
    prerequisite_id: Mapped[int] = mapped_column(ForeignKey('launch_milestones.id'))
