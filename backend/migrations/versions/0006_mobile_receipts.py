"""Replay-safe mobile submissions."""
from alembic import op
import sqlalchemy as sa

revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('mobile_receipts',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('pilgrim_id', sa.Integer(), sa.ForeignKey('pilgrims.id'), nullable=False),
        sa.Column('operation', sa.String(180), nullable=False),
        sa.Column('key', sa.String(120), nullable=False),
        sa.Column('fingerprint', sa.String(64), nullable=False),
        sa.Column('result', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('pilgrim_id', 'operation', 'key'))


def downgrade():
    op.drop_table('mobile_receipts')
