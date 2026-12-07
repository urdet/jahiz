"""Calendar interpretation shared by the pilgrim overview, controls and staff counts."""
from datetime import timezone
from zoneinfo import ZoneInfo
from sqlalchemy import select
from backend.models import IndividualProgram, JourneySession, Session, SessionReport, utcnow
from backend.services.platform_notifications import settings


def calendar(db, row, parent=None):
    journey = parent or (row if isinstance(row, JourneySession) else None)
    zone = ZoneInfo((journey and journey.schedule_timezone) or settings(db)['timezone'])
    when = row.scheduled_at
    if when.tzinfo is None:
        # The journey writer stores schedule wall time in SQLite. Standalone
        # legacy seed rows and normalized legacy plan writes use UTC.
        when = when.replace(tzinfo=zone if journey else timezone.utc)
    return when.astimezone(zone), zone


def parent_for(db, row):
    return next((j for j in db.scalars(select(JourneySession).where(JourneySession.pilgrim_id == row.pilgrim_id))
                 if row.id in j.legacy_session_ids), None)


def effective_status(db, row):
    if not isinstance(row, JourneySession):
        return 'interrupted' if row.status == 'stopped' else row.status
    if row.status in ('completed', 'interrupted'):
        return row.status
    children = [db.get(Session, i) for i in row.legacy_session_ids]
    if children and all(child and child.status in ('completed', 'stopped') for child in children):
        return 'interrupted' if any(child.status == 'stopped' for child in children) else 'completed'
    return row.status


def available_actions(db, person, row, *, parent=None, now=None):
    status = effective_status(db, row)
    if not person.consent or person.suspended or status in ('completed', 'interrupted'):
        return []
    if isinstance(row, JourneySession):
        parent = row
        if db.scalar(select(SessionReport.id).where(SessionReport.session_id.in_(row.legacy_session_ids))):
            return []
    if parent and (db.get(IndividualProgram, parent.program_id).status != 'active' or
                   effective_status(db, parent) in ('completed', 'interrupted')):
        return []
    when, zone = calendar(db, row, parent)
    current = (now or utcnow()).astimezone(zone)
    if when > current:
        return []
    # A late offline report/stop is evidence. A missed session cannot start anew.
    actions = ['report', 'interrupt']
    if when.date() == current.date():
        actions.extend(['resume'] if status in ('paused', 'resting') else ['start', 'pause', 'rest'])
    return actions
