"""Run from a scheduler after migrations: python tools/dispatch_reminders.py.

DATABASE_URL must explicitly name the intended database. This command commits
durable in-app events; repeat or concurrent runs cannot duplicate a session event.
It never migrates, seeds, starts a server or sends through unavailable transports.
"""
import argparse
import json
import os
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description='Dispatch due Jahiz session reminders once')
    parser.add_argument('--database-url', default=os.getenv('DATABASE_URL'),
                        help='Explicit database URL (or set DATABASE_URL)')
    args = parser.parse_args()
    if not args.database_url:
        parser.error('Set DATABASE_URL or --database-url; no default persistent database is selected')
    os.environ['DATABASE_URL'] = args.database_url
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from backend.core.database import SessionLocal, engine
    from backend.models import ReminderDispatch
    from backend.services.reminders import dispatch_reminders
    try:
        with SessionLocal() as db:
            result = dispatch_reminders(db)
            db.commit()
        print(json.dumps(result, ensure_ascii=False))
    finally:
        engine.dispose()


if __name__ == '__main__':
    main()
