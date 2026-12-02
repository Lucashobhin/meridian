"""Separate launch milestones; no changes to onboarding or existing records."""
from alembic import op
import sqlalchemy as sa
revision = '0007_establishment'
down_revision = '0006_school_discovery'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('launch_milestones',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('agreement_service_id', sa.Integer(), sa.ForeignKey('agreement_services.id'), nullable=False),
        sa.Column('title', sa.String(150), nullable=False),
        sa.Column('phase', sa.String(100), nullable=False),
        sa.Column('guidance', sa.Text(), nullable=False),
        sa.Column('owner_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('coordinator_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('due_date', sa.Date(), nullable=False),
        sa.Column('is_required', sa.Boolean(), nullable=False),
        sa.Column('requires_evidence', sa.Boolean(), nullable=False),
        sa.Column('evidence_requirement', sa.Text(), nullable=False),
        sa.Column('evidence_task_id', sa.Integer(), sa.ForeignKey('compliance_tasks.id'), unique=True),
        sa.Column('status', sa.String(20), server_default='NOT_STARTED', nullable=False),
        sa.Column('blocker', sa.Text(), server_default='', nullable=False),
        sa.Column('progress_note', sa.Text(), server_default='', nullable=False),
        sa.Column('version', sa.Integer(), server_default='1', nullable=False),
        sa.Column('created_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True)),
        sa.Column('completed_by', sa.Integer(), sa.ForeignKey('users.id')),
        sa.CheckConstraint("status IN ('NOT_STARTED','IN_PROGRESS','BLOCKED','COMPLETED')", name='ck_launch_status'),
        sa.CheckConstraint("(status = 'BLOCKED' AND length(trim(blocker)) > 0) OR (status <> 'BLOCKED' AND blocker = '')", name='ck_launch_blocker'),
        sa.CheckConstraint("(status = 'COMPLETED' AND completed_at IS NOT NULL AND completed_by IS NOT NULL AND length(trim(progress_note)) > 0) OR (status <> 'COMPLETED' AND completed_at IS NULL AND completed_by IS NULL)", name='ck_launch_completion'),
        sa.CheckConstraint('version >= 1', name='ck_launch_version'),
        sa.CheckConstraint("NOT requires_evidence OR status <> 'COMPLETED' OR evidence_task_id IS NOT NULL", name='ck_launch_evidence'))
    op.create_index('ix_launch_milestones_agreement_service_id','launch_milestones',['agreement_service_id'])
    op.create_table('launch_dependencies',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('milestone_id', sa.Integer(), sa.ForeignKey('launch_milestones.id'), nullable=False),
        sa.Column('prerequisite_id', sa.Integer(), sa.ForeignKey('launch_milestones.id'), nullable=False),
        sa.UniqueConstraint('milestone_id','prerequisite_id',name='uq_launch_dependency'),
        sa.CheckConstraint('milestone_id <> prerequisite_id',name='ck_launch_dependency_self'))
    op.create_index('ix_launch_dependencies_milestone_id','launch_dependencies',['milestone_id'])


def downgrade():
    op.drop_table('launch_dependencies')
    op.drop_table('launch_milestones')
