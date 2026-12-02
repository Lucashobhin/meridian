"""Add offering documentation without changing existing catalog or agreement rows."""
from alembic import op
import sqlalchemy as sa

revision = '0005_package_offerings'
down_revision = '0004_service_requests'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('package_offerings',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('package_id', sa.Integer(), sa.ForeignKey('packages.id'), nullable=False, unique=True),
        sa.Column('target_customers', sa.Text(), nullable=False),
        sa.Column('applicable_stages', sa.String(20), nullable=False),
        sa.Column('eligibility_criteria', sa.Text(), nullable=False),
        sa.Column('deliverables', sa.Text(), nullable=False),
        sa.Column('delivery_approach', sa.Text(), nullable=False),
        sa.Column('commercial_notes', sa.Text(), nullable=False),
        sa.Column('updated_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("applicable_stages IN ('ESTABLISHMENT', 'OPERATIONAL', 'BOTH')", name='ck_offering_stages'),
        sa.CheckConstraint('version >= 1', name='ck_offering_version'),
    )


def downgrade():
    op.drop_table('package_offerings')
