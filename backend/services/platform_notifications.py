from backend.core.database import flush
"""Durable in-app delivery; external channels explicitly record unavailable transport."""
from sqlalchemy import select
from backend.models import (User, SupervisorAssignment, CohortMember, CohortSupervisor,
    WaitingEntry, PlatformSetting, Notification, NotificationDelivery)

DEFAULT_SETTINGS = {'platform_name': 'جاهز', 'contact_email': 'contact@jahiz.example',
                    'locale': 'ar', 'timezone': 'Africa/Casablanca',
                    'notification_channels': ['in_app'], 'session_reminders': True}


def settings(db):
    return {**DEFAULT_SETTINGS, **{s.key: s.value['value'] for s in db.scalars(select(PlatformSetting))}}


def notify(db, kind, recipient, event, title, body='', **data):
    row = Notification(recipient_kind=kind, recipient_id=recipient, event=event,
                       title=title, body=body, data=data, delivery_status='available')
    db.add(row)
    flush(db)
    db.add(NotificationDelivery(notification_id=row.id, channel='in_app', status='available'))
    for channel in settings(db)['notification_channels']:
        if channel != 'in_app':
            db.add(NotificationDelivery(notification_id=row.id, channel=channel, status='blocked',
                   error=f'No {channel} provider/credentials configured; no external message sent'))
    return row


def notify_admins(db, event, title, body='', **data):
    for uid in db.scalars(select(User.id).where(User.role == 'ADMIN', User.active == True)):
        notify(db, 'staff', uid, event, title, body, **data)


def notify_responsible(db, pid, event, title, body='', **data):
    direct = db.scalar(select(User.id).join(SupervisorAssignment, SupervisorAssignment.supervisor_id == User.id)
                       .where(SupervisorAssignment.pilgrim_id == pid, User.active.is_(True)))
    if direct is not None:
        notify(db, 'staff', direct, event, title, body, pilgrim_id=pid, **data)
        return
    cohort = list(db.scalars(select(User.id).join(CohortSupervisor, CohortSupervisor.supervisor_id == User.id)
                  .join(CohortMember, CohortMember.cohort_id == CohortSupervisor.cohort_id)
                  .where(CohortMember.pilgrim_id == pid, User.active.is_(True)).distinct()))
    waiting = db.scalar(select(WaitingEntry.id).where(WaitingEntry.pilgrim_id == pid))
    recipients = set(cohort)
    if waiting is not None or not recipients:
        recipients.update(db.scalars(select(User.id).where(User.role == 'ADMIN', User.active.is_(True))))
    for uid in sorted(recipients):
        notify(db, 'staff', uid, event, title, body, pilgrim_id=pid, **data)
