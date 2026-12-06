from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
import os
import subprocess
import sys
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker
from backend.tests.test_workflow import env, auth
from backend.models import (Base, User, Pilgrim, SupervisorAssignment, IndividualProgram,
    JourneySession, PlatformSetting, ReminderDispatch, Notification)
from backend.services.reminders import dispatch_reminders


def journey(db, pid, when, *, status='planned', program_status='active', schedule_timezone=None):
    program = IndividualProgram(pilgrim_id=pid, name='حصة اختبار', definition={'days': []},
        start_date=when.date(), status=program_status, author_id=1)
    db.add(program); db.flush()
    session = JourneySession(program_id=program.id, pilgrim_id=pid, day=1, session_key='test',
        name='حصة اليوم', scheduled_at=when, schedule_timezone=schedule_timezone,
        prescription=[], legacy_session_ids=[], status=status)
    db.add(session); db.flush()
    return session


def test_reminders_timezone_due_filter_opt_out_and_idempotence(env):
    c, db = env
    db.get(Pilgrim, 1).consent = True
    db.add(PlatformSetting(key='timezone', value={'value': 'Africa/Casablanca'}))
    db.add(PlatformSetting(key='session_reminders', value={'value': False}))
    # UTC schedule snapshot remains a Casablanca-today event across midnight.
    due = journey(db, 1, datetime(2026, 1, 1, 23, 15), schedule_timezone='UTC')
    journey(db, 1, datetime(2026, 1, 1, 23, 45))  # Previous local day.
    journey(db, 1, datetime(2026, 1, 2, 1, 0))  # Today but not due yet.
    journey(db, 1, datetime(2026, 1, 2, 0, 15), status='completed')
    journey(db, 1, datetime(2026, 1, 2, 0, 15), program_status='draft')
    db.get(Pilgrim, 2).suspended = True
    journey(db, 2, datetime(2026, 1, 2, 0, 15))
    db.get(Pilgrim, 3).consent = False
    journey(db, 3, datetime(2026, 1, 2, 0, 15))
    db.commit()
    now = datetime(2026, 1, 1, 23, 30, tzinfo=timezone.utc)
    assert dispatch_reminders(db, now=now)['dispatched'] == 0
    assert db.scalar(select(func.count(ReminderDispatch.id))) == 0
    db.get(PlatformSetting, 'session_reminders').value = {'value': True}
    db.commit()
    result = dispatch_reminders(db, now=now)
    db.commit()
    assert result['local_date'] == '2026-01-02' and result['dispatched'] == 1
    assert dispatch_reminders(db, now=now)['dispatched'] == 0
    db.commit()
    marker = db.scalar(select(ReminderDispatch))
    assert marker.session_id == due.id and marker.local_date == date(2026, 1, 2)
    notifications = list(db.scalars(select(Notification).where(Notification.event == 'session_reminder')))
    assert {(n.recipient_kind, n.recipient_id) for n in notifications} == {('pilgrim', 1), ('staff', 2)}


def test_reminder_endpoint_is_admin_only(env):
    c, db = env
    for headers in ({}, auth(2), auth(1, 'pilgrim')):
        assert c.post('/api/platform/reminders/dispatch', headers=headers).status_code in (401, 403)
    response = c.post('/api/platform/reminders/dispatch', headers=auth(1))
    assert response.status_code == 200
    assert response.json()['dispatched'] == 0


def test_concurrent_reminder_workers_deliver_one_event(tmp_path):
    engine = create_engine('sqlite:///' + (tmp_path / 'reminders.db').as_posix(),
        connect_args={'check_same_thread': False, 'timeout': 15})
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as db:
        db.add(User(id=1, name='مشرف', email='s@test.test', password_hash='unused',
            role='ENCADRANT', active=True, clinical_authority=False))
        db.add(Pilgrim(id=1, name='حاج', age=65, city='الرباط', consent=True))
        db.flush()
        db.add(SupervisorAssignment(pilgrim_id=1, supervisor_id=1))
        db.add(PlatformSetting(key='timezone', value={'value': 'UTC'}))
        journey(db, 1, datetime(2026, 1, 2, 9, 0))
        db.commit()
    def run(_):
        with factory() as db:
            result = dispatch_reminders(db, now=datetime(2026, 1, 2, 10, tzinfo=timezone.utc))
            db.commit()
            return result['dispatched']
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(run, [1, 2])) == [0, 1]
    with factory() as db:
        assert db.scalar(select(func.count(ReminderDispatch.id))) == 1
        assert db.scalar(select(func.count(Notification.id)).where(Notification.event == 'session_reminder')) == 2
    engine.dispose()


def test_reminder_cli_requires_explicit_database_and_commits(tmp_path):
    clean_env = {k: v for k, v in os.environ.items() if k != 'DATABASE_URL'}
    missing = subprocess.run([sys.executable, '-B', 'tools/dispatch_reminders.py'],
        env=clean_env, capture_output=True, text=True)
    assert missing.returncode == 2 and 'no default persistent database' in missing.stderr
    database = 'sqlite:///' + (tmp_path / 'cli.db').as_posix()
    engine = create_engine(database)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    with factory() as db:
        db.add(User(id=1, name='مشرف', email='s@test.test', password_hash='unused',
            role='ENCADRANT', active=True, clinical_authority=False))
        db.add(Pilgrim(id=1, name='حاج', age=65, city='الرباط', consent=True))
        db.flush()
        db.add(SupervisorAssignment(pilgrim_id=1, supervisor_id=1))
        db.add(PlatformSetting(key='timezone', value={'value': 'UTC'}))
        journey(db, 1, datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0), schedule_timezone='UTC')
        db.commit()
    for expected in (1, 0):
        run = subprocess.run([sys.executable, '-B', 'tools/dispatch_reminders.py', '--database-url', database],
            env=clean_env, capture_output=True, text=True, encoding='utf-8')
        assert run.returncode == 0, run.stderr
        import json
        assert json.loads(run.stdout)['dispatched'] == expected
    with factory() as db:
        assert db.scalar(select(func.count(ReminderDispatch.id))) == 1
    engine.dispose()
