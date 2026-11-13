"""Regenerate the initial revision only before a first release; never on existing deployments."""
from pathlib import Path
from sqlalchemy import create_engine
from alembic.migration import MigrationContext
from alembic.autogenerate import produce_migrations,render_python_code
from backend.core.database import Base
import backend.models
with create_engine('sqlite://').connect() as connection:
    migration=produce_migrations(MigrationContext.configure(connection),Base.metadata)
    upgrade=render_python_code(migration.upgrade_ops)
    downgrade=render_python_code(migration.downgrade_ops)
header='"""Initial JAHIZ schema. Immutable baseline."""\nfrom alembic import op\nimport sqlalchemy as sa\nrevision="0001"\ndown_revision=None\nbranch_labels=None\ndepends_on=None\n'
Path('backend/migrations/versions/0001_initial.py').write_text(header+'\ndef upgrade():\n'+upgrade+'\n\ndef downgrade():\n'+downgrade+'\n',encoding='utf-8')
