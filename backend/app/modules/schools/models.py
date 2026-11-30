from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SchoolStage(str, Enum):
    ESTABLISHMENT = 'ESTABLISHMENT'
    OPERATIONAL = 'OPERATIONAL'


class SchoolStatus(str, Enum):
    PROSPECT = 'PROSPECT'
    QUALIFIED = 'QUALIFIED'
    ONBOARDING = 'ONBOARDING'
    ACTIVE = 'ACTIVE'


class School(Base):
    __tablename__ = 'schools'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    city: Mapped[str] = mapped_column(String(100))
    state: Mapped[str] = mapped_column(String(100))
    contact_name: Mapped[str] = mapped_column(String(100))
    contact_email: Mapped[str] = mapped_column(String(255))
    contact_phone: Mapped[str | None] = mapped_column(String(30))
    stage: Mapped[SchoolStage] = mapped_column(SAEnum(SchoolStage, name='school_stage', native_enum=False, create_constraint=True, validate_strings=True))
    status: Mapped[SchoolStatus] = mapped_column(SAEnum(SchoolStatus, name='school_status', native_enum=False, create_constraint=True, validate_strings=True), server_default='PROSPECT')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class SchoolMembership(Base):
    __tablename__ = 'school_memberships'
    __table_args__ = (UniqueConstraint('school_id', 'user_id', name='uq_school_membership'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey('schools.id'))
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
