"""Add saved program drafts without changing existing mobile tables."""
from alembic import op
import sqlalchemy as sa
revision='0002'
down_revision='0001'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('pilgrims',sa.Column('intake',sa.JSON(),nullable=True))
    op.add_column('sessions',sa.Column('instructions',sa.String(1000),nullable=True))
    op.create_table('program_plans',
        sa.Column('id',sa.Integer(),primary_key=True),
        sa.Column('pilgrim_id',sa.Integer(),sa.ForeignKey('pilgrims.id'),nullable=False),
        sa.Column('author_id',sa.Integer(),sa.ForeignKey('users.id'),nullable=False),
        sa.Column('name',sa.String(150),nullable=False),
        sa.Column('objectives',sa.String(2000),nullable=False),
        sa.Column('weeks',sa.Integer(),nullable=False),
        sa.Column('schedule',sa.JSON(),nullable=False),
        sa.Column('status',sa.String(20),nullable=False),
        sa.Column('revision',sa.Integer(),nullable=False),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False))

def downgrade():
    op.drop_table('program_plans')
    op.drop_column('sessions','instructions')
    op.drop_column('pilgrims','intake')
