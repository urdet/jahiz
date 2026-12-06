"""Pilgrim registration and supervised cohorts. Frozen schema."""
from alembic import op
import sqlalchemy as sa
revision='0003'
down_revision='0002'
branch_labels=None
depends_on=None
def upgrade():
    op.create_table('pilgrim_accounts',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('email',sa.String(180),nullable=False,unique=True),sa.Column('password_hash',sa.String(255),nullable=False),sa.Column('pilgrim_id',sa.Integer(),sa.ForeignKey('pilgrims.id'),nullable=False,unique=True))
    op.create_table('cohorts',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('name',sa.String(150),nullable=False),sa.Column('description',sa.String(2000),nullable=False),sa.Column('weeks',sa.Integer(),nullable=False),sa.Column('schedule',sa.JSON(),nullable=False),sa.Column('revision',sa.Integer(),nullable=False))
    op.create_table('cohort_supervisors',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('cohort_id',sa.Integer(),sa.ForeignKey('cohorts.id'),nullable=False),sa.Column('supervisor_id',sa.Integer(),sa.ForeignKey('users.id'),nullable=False),sa.UniqueConstraint('cohort_id','supervisor_id'))
    op.create_table('cohort_members',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('cohort_id',sa.Integer(),sa.ForeignKey('cohorts.id'),nullable=False),sa.Column('pilgrim_id',sa.Integer(),sa.ForeignKey('pilgrims.id'),nullable=False,unique=True))
def downgrade():
    for table in ('cohort_members','cohort_supervisors','cohorts','pilgrim_accounts'): op.drop_table(table)
