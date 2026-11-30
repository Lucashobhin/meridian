from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Numeric, String, Text, UniqueConstraint, true
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Service(Base):
    __tablename__ = 'services'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    description: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(80))
    provider_responsibility: Mapped[str] = mapped_column(Text)
    school_responsibility: Mapped[str] = mapped_column(Text)
    exclusions: Mapped[str] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=true())


class Package(Base):
    __tablename__ = 'packages'
    __table_args__ = (CheckConstraint('annual_fee >= 0', name='ck_package_fee_nonnegative'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    description: Mapped[str] = mapped_column(Text)
    annual_fee: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    pricing_basis: Mapped[str] = mapped_column(String(120))
    support_limits: Mapped[str] = mapped_column(Text)
    exclusions: Mapped[str] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=true())


class PackageService(Base):
    __tablename__ = 'package_services'
    __table_args__ = (UniqueConstraint('package_id', 'service_id', name='uq_package_service'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    package_id: Mapped[int] = mapped_column(ForeignKey('packages.id'))
    service_id: Mapped[int] = mapped_column(ForeignKey('services.id'), index=True)
