from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from sqlalchemy import CheckConstraint, Date, DateTime, Enum as SAEnum, ForeignKey, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class AgreementStatus(str, Enum):
    DRAFT = 'DRAFT'
    APPROVED = 'APPROVED'


class Agreement(Base):
    __tablename__ = 'agreements'
    __table_args__ = (
        CheckConstraint('annual_fee >= 0', name='ck_agreement_fee'),
        CheckConstraint('end_date > start_date AND renewal_date >= start_date AND renewal_date <= end_date', name='ck_agreement_dates'),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey('schools.id'), index=True)
    package_id: Mapped[int] = mapped_column(ForeignKey('packages.id'))
    package_name: Mapped[str] = mapped_column(String(120))
    annual_fee: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    pricing_basis: Mapped[str] = mapped_column(String(120))
    support_limits: Mapped[str] = mapped_column(Text)
    exclusions: Mapped[str] = mapped_column(Text)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    renewal_date: Mapped[date] = mapped_column(Date, index=True)
    status: Mapped[AgreementStatus] = mapped_column(SAEnum(AgreementStatus, name='agreement_status', native_enum=False, create_constraint=True, validate_strings=True), server_default='DRAFT')
    created_by: Mapped[int] = mapped_column(ForeignKey('users.id'))
    approved_by: Mapped[int | None] = mapped_column(ForeignKey('users.id'))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AgreementService(Base):
    __tablename__ = 'agreement_services'
    __table_args__ = (UniqueConstraint('agreement_id', 'service_id', name='uq_agreement_service'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    agreement_id: Mapped[int] = mapped_column(ForeignKey('agreements.id'), index=True)
    service_id: Mapped[int] = mapped_column(ForeignKey('services.id'))
    service_name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(80))
    scope: Mapped[str] = mapped_column(Text)
    provider_responsibility: Mapped[str] = mapped_column(Text)
    school_responsibility: Mapped[str] = mapped_column(Text)
    exclusions: Mapped[str] = mapped_column(Text)
