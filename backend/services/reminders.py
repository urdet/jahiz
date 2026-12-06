"""Scheduler-safe due-session reminders. No process-local scheduler or fake delivery."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from sqlalchemy import select, update
from backend.core.database import flush
from backend.models import JourneySession, IndividualProgram, Pilgrim, ReminderDispatch, Session
from backend.services.workflow import audit
from backend.services.platform_notifications import settings, notify, notify_responsible


def dispatch_reminders(db, *, actor=None, now=None):
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError('Reminder clock must be timezone-aware')
    config = settings(db)
    zone = ZoneInfo(config['timezone'])
    local_now = now.astimezone(zone)
    result = {'enabled': config['session_reminders'], 'timezone': config['timezone'],
              'local_date': local_now.date().isoformat(), 'dispatched': 0}
    if not result['enabled']:
        return result

    # SQLite needs a writer lock before the read/check/insert sequence. PostgreSQL
    # workers claim session rows, while the unique constraint is the durable guard.
    if db.bind.dialect.name == 'sqlite':
        db.execute(update(JourneySession).where(JourneySession.status == 'planned')
                   .values(status=JourneySession.status))
    query = (select(JourneySession).join(IndividualProgram)
             .where(JourneySession.status == 'planned', IndividualProgram.status == 'active')
             .order_by(JourneySession.id)
             .with_for_update(skip_locked=True, of=JourneySession))
    for session in db.scalars(query):
        when = session.scheduled_at
        # SQLite stores the existing platform schedule as naive local wall time;
        # PostgreSQL retains the timezone-aware instant.
        schedule_zone = ZoneInfo(session.schedule_timezone) if session.schedule_timezone else zone
        when = (when.replace(tzinfo=schedule_zone) if when.tzinfo is None else when).astimezone(zone)
        if when.date() != local_now.date() or when > local_now:
            continue
        if db.scalar(select(ReminderDispatch.id).where(ReminderDispatch.session_id == session.id)):
            continue
        person = db.scalar(select(Pilgrim).where(Pilgrim.id == session.pilgrim_id)
                           .with_for_update().execution_options(populate_existing=True))
        if not person or not person.consent or person.suspended:
            continue
        # Existing mobile can complete bridged exercise rows without touching the
        # journey status. Do not remind about an already completed legacy session.
        legacy = [db.get(Session, sid) for sid in session.legacy_session_ids]
        if legacy and all(s and s.status in ('completed', 'stopped') for s in legacy):
            continue
        db.add(ReminderDispatch(session_id=session.id, local_date=local_now.date(), timezone=config['timezone']))
        flush(db)
        notify(db, 'pilgrim', person.id, 'session_reminder', 'موعد حصة التحضير',
               session.name, session_id=session.id, program_id=session.program_id)
        notify_responsible(db, person.id, 'session_reminder', 'حصة مستحقة اليوم',
                           person.name, session_id=session.id, program_id=session.program_id)
        audit(db, actor, 'SESSION_REMINDER_DISPATCHED', person.id,
              session_id=session.id, timezone=config['timezone'], local_date=local_now.date().isoformat())
        result['dispatched'] += 1
    flush(db)
    return result
