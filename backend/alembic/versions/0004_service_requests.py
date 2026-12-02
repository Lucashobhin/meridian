"""Add independent service request storage; no existing records are changed."""
from alembic import op
import sqlalchemy as sa

revision = '0004_service_requests'
down_revision = '0003_operations'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'service_requests',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('agreement_service_id', sa.Integer(), sa.ForeignKey('agreement_services.id'), nullable=False),
        sa.Column('title', sa.String(150), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('priority', sa.Enum('LOW', 'MEDIUM', 'HIGH', name='sr_priority', native_enum=False, create_constraint=True), nullable=False),
        sa.Column('status', sa.Enum('OPEN', 'ASSIGNED', 'IN_PROGRESS', 'RESOLVED', 'CLOSED', name='sr_status', native_enum=False, create_constraint=True), nullable=False, server_default='OPEN'),
        sa.Column('created_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('assigned_to', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('due_date', sa.Date()),
        sa.Column('resolution', sa.Text()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('closed_at', sa.DateTime(timezone=True)),
        sa.CheckConstraint("(status = 'OPEN' AND assigned_to IS NULL AND due_date IS NULL) OR (status <> 'OPEN' AND assigned_to IS NOT NULL AND due_date IS NOT NULL)", name='ck_sr_assignment'),
        sa.CheckConstraint("(status IN ('RESOLVED', 'CLOSED') AND resolution IS NOT NULL) OR (status NOT IN ('RESOLVED', 'CLOSED') AND resolution IS NULL)", name='ck_sr_resolution'),
        sa.CheckConstraint("(status = 'CLOSED' AND closed_at IS NOT NULL) OR (status <> 'CLOSED' AND closed_at IS NULL)", name='ck_sr_closure'),
    )
    op.create_index('ix_service_requests_agreement_service_id', 'service_requests', ['agreement_service_id'])
    op.create_index('ix_service_requests_status', 'service_requests', ['status'])


def downgrade():
    op.drop_index('ix_service_requests_status', table_name='service_requests')
    op.drop_index('ix_service_requests_agreement_service_id', table_name='service_requests')
    op.drop_table('service_requests')
