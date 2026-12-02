from datetime import date, datetime
from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class Discovery(Base):
    __tablename__ = 'school_discoveries'
    __table_args__ = (
        CheckConstraint("decision IN ('PENDING', 'NURTURE', 'DECLINED', 'QUALIFIED')", name='ck_discovery_decision'),
        CheckConstraint('version >= 1', name='ck_discovery_version'),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey('schools.id'), unique=True)
    lead_source: Mapped[str] = mapped_column(Text)
    initial_requirements: Mapped[str] = mapped_column(Text)
    promoter_objectives: Mapped[str] = mapped_column(Text)
    affiliation: Mapped[str] = mapped_column(Text)
    infrastructure_readiness: Mapped[str] = mapped_column(Text)
    funding_readiness: Mapped[str] = mapped_column(Text)
    decision_authority: Mapped[str] = mapped_column(Text)
    needs: Mapped[str] = mapped_column(Text)
    constraints: Mapped[str] = mapped_column(Text)
    scope_fit: Mapped[str] = mapped_column(Text)
    capacity_assessment: Mapped[str] = mapped_column(Text)
    expectations: Mapped[str] = mapped_column(Text)
    decision: Mapped[str] = mapped_column(String(20))
    decision_reason: Mapped[str] = mapped_column(Text)
    follow_up_date: Mapped[date | None] = mapped_column(Date)
    owner_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    updated_by: Mapped[int] = mapped_column(ForeignKey('users.id'))
    version: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
