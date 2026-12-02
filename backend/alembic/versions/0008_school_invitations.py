"""Add invitations without changing existing users, school memberships or lifecycle."""
from alembic import op
import sqlalchemy as sa
revision = '0008_school_invitations'
down_revision = '0007_establishment'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('school_invitations',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('school_id', sa.Integer(), sa.ForeignKey('schools.id'), nullable=False),
        sa.Column('full_name', sa.String(100), nullable=False),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('pending_email', sa.String(255), unique=True),
        sa.Column('token_hash', sa.String(64), unique=True, nullable=False),
        sa.Column('status', sa.String(12), server_default='PENDING', nullable=False),
        sa.Column('created_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('accepted_user_id', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('closed_at', sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('PENDING','ACCEPTED','REVOKED')", name='ck_invitation_status'),
        sa.CheckConstraint("(status = 'PENDING' AND pending_email IS NOT NULL AND pending_email = email AND accepted_user_id IS NULL AND closed_at IS NULL) OR (status = 'ACCEPTED' AND pending_email IS NULL AND accepted_user_id IS NOT NULL AND closed_at IS NOT NULL) OR (status = 'REVOKED' AND pending_email IS NULL AND accepted_user_id IS NULL AND closed_at IS NOT NULL)", name='ck_invitation_lifecycle'))
    op.create_index('ix_school_invitations_school_id', 'school_invitations', ['school_id'])


def downgrade():
    op.drop_index('ix_school_invitations_school_id', table_name='school_invitations')
    op.drop_table('school_invitations')
