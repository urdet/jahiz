"""Verify frozen additive migrations using disposable SQLite only; never regenerate."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory


def main():
    with TemporaryDirectory(prefix='jahiz-schema-') as temporary:
        os.environ['DATABASE_URL'] = 'sqlite:///' + (Path(temporary) / 'schema.db').as_posix()
        from alembic import command
        from alembic.config import Config
        from alembic.autogenerate import compare_metadata
        from alembic.migration import MigrationContext
        from backend.core.database import Base, engine
        import backend.models
        config = Config('backend/alembic.ini')
        command.upgrade(config, 'head')
        with engine.connect() as connection:
            assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []
        command.downgrade(config, '0003')
        command.upgrade(config, 'head')
        with engine.connect() as connection:
            assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []
        engine.dispose()
        print('Disposable migration roundtrip passed; metadata matches head.')


if __name__ == '__main__':
    main()
