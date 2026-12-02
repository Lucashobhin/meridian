from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class SchoolInvitation(Base):
    __tablename__ = 'school_invitations'
    __table_args__ = (
        CheckConstraint("status IN ('PENDING','ACCEPTED','REVOKED')", name='ck_invitation_status'),
        CheckConstraint("(status = 'PENDING' AND pending_email IS NOT NULL AND pending_email = email AND accepted_user_id IS NULL AND closed_at IS NULL) OR (status = 'ACCEPTED' AND pending_email IS NULL AND accepted_user_id IS NOT NULL AND closed_at IS NOT NULL) OR (status = 'REVOKED' AND pending_email IS NULL AND accepted_user_id IS NULL AND closed_at IS NOT NULL)", name='ck_invitation_lifecycle'),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey('schools.id'), index=True)
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255))
    pending_email: Mapped[str | None] = mapped_column(String(255), unique=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    status: Mapped[str] = mapped_column(String(12), server_default='PENDING')
    created_by: Mapped[int] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    accepted_user_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
