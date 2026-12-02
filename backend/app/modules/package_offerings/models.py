from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class PackageOffering(Base):
    __tablename__ = 'package_offerings'
    __table_args__ = (
        CheckConstraint("applicable_stages IN ('ESTABLISHMENT', 'OPERATIONAL', 'BOTH')", name='ck_offering_stages'),
        CheckConstraint('version >= 1', name='ck_offering_version'),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    package_id: Mapped[int] = mapped_column(ForeignKey('packages.id'), unique=True)
    target_customers: Mapped[str] = mapped_column(Text)
    applicable_stages: Mapped[str] = mapped_column(String(20))
    eligibility_criteria: Mapped[str] = mapped_column(Text)
    deliverables: Mapped[str] = mapped_column(Text)
    delivery_approach: Mapped[str] = mapped_column(Text)
    commercial_notes: Mapped[str] = mapped_column(Text)
    updated_by: Mapped[int] = mapped_column(ForeignKey('users.id'))
    version: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
