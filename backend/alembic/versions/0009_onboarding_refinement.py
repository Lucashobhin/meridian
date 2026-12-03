"""Add traceable evidence links without altering existing milestone rows."""
from alembic import op
import sqlalchemy as sa
revision = '0009_onboarding_refinement'
down_revision = '0008_school_invitations'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('onboarding_evidence_links',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('milestone_id', sa.Integer(), sa.ForeignKey('milestones.id'), nullable=False),
        sa.Column('task_id', sa.Integer(), sa.ForeignKey('compliance_tasks.id'), nullable=False),
        sa.UniqueConstraint('milestone_id', name='uq_onboarding_evidence_milestone'))


def downgrade():
    # Do not silently discard actual evidence links. Restore the pre-release backup
    # if rolling back after the refined workflow has been used.
    bind = op.get_bind()
    if not op.get_context().as_sql and bind.execute(sa.text('SELECT count(*) FROM onboarding_evidence_links')).scalar():
        raise RuntimeError('Evidence links exist; restore the pre-release database backup instead of downgrading.')
    op.drop_table('onboarding_evidence_links')
