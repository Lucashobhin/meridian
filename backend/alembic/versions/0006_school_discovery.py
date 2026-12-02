"""Add discovery records; keep school states and existing data unchanged."""
from alembic import op
import sqlalchemy as sa

revision = '0006_school_discovery'
down_revision = '0005_package_offerings'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('school_discoveries',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('school_id', sa.Integer(), sa.ForeignKey('schools.id'), nullable=False, unique=True),
        sa.Column('lead_source', sa.Text(), nullable=False),
        sa.Column('initial_requirements', sa.Text(), nullable=False),
        sa.Column('promoter_objectives', sa.Text(), nullable=False),
        sa.Column('affiliation', sa.Text(), nullable=False),
        sa.Column('infrastructure_readiness', sa.Text(), nullable=False),
        sa.Column('funding_readiness', sa.Text(), nullable=False),
        sa.Column('decision_authority', sa.Text(), nullable=False),
        sa.Column('needs', sa.Text(), nullable=False),
        sa.Column('constraints', sa.Text(), nullable=False),
        sa.Column('scope_fit', sa.Text(), nullable=False),
        sa.Column('capacity_assessment', sa.Text(), nullable=False),
        sa.Column('expectations', sa.Text(), nullable=False),
        sa.Column('decision', sa.String(20), nullable=False),
        sa.Column('decision_reason', sa.Text(), nullable=False),
        sa.Column('follow_up_date', sa.Date(), nullable=True),
        sa.Column('owner_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('updated_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("decision IN ('PENDING', 'NURTURE', 'DECLINED', 'QUALIFIED')", name='ck_discovery_decision'),
        sa.CheckConstraint('version >= 1', name='ck_discovery_version'),
    )


def downgrade():
    op.drop_table('school_discoveries')
