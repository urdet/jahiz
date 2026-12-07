"""Align generated IDs with existing synthetic records in PostgreSQL."""
from alembic import op

from backend.core.seed_sequences import ALIGN_DEMO_SEQUENCES

revision = '0007'
down_revision = '0006'
branch_labels = None
depends_on = None


def upgrade():
    if op.get_context().dialect.name == 'postgresql':
        op.execute(ALIGN_DEMO_SEQUENCES)


def downgrade():
    # Keep issued IDs monotonic when rolling back.
    pass
