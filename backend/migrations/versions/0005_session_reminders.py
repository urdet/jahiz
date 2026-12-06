"""Durable idempotent due-session reminder dispatches; additive."""
from alembic import op
import sqlalchemy as sa

revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('journey_sessions', sa.Column('schedule_timezone', sa.String(100), nullable=True))
    op.create_table('reminder_dispatches',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('session_id', sa.Integer(), nullable=False),
        sa.Column('local_date', sa.Date(), nullable=False),
        sa.Column('timezone', sa.String(100), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['session_id'], ['journey_sessions.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('session_id'))


def downgrade():
    op.drop_table('reminder_dispatches')
    op.drop_column('journey_sessions', 'schedule_timezone')
