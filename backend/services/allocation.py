from backend.core.database import flush
"""Capacity is 49 unique direct responsibilities; cohort access is independent.

Every allocation/deactivation path first locks all supervisor rows in ID order.
PostgreSQL uses FOR UPDATE; SQLite obtains its writer lock before reading counts.
This serializes capacity decisions across workers, including queue promotion.
"""
from fastapi import HTTPException
from sqlalchemy import select, update, func
from backend.models import User, Pilgrim, SupervisorAssignment, WaitingEntry
from backend.services.workflow import audit
from backend.services.platform_notifications import notify, notify_admins

CAPACITY = 49


def allocation_lock(db):
    if db.bind.dialect.name == 'sqlite':
        db.execute(update(User).where(User.role == 'ENCADRANT').values(active=User.active))
    else:
        list(db.scalars(select(User).where(User.role == 'ENCADRANT').order_by(User.id).with_for_update()))


def counts(db):
    return dict(db.execute(select(SupervisorAssignment.supervisor_id, func.count(SupervisorAssignment.id))
                          .group_by(SupervisorAssignment.supervisor_id)).all())


def capacity_rows(db):
    used = counts(db)
    return [{'id': u.id, 'name': u.name, 'email': u.email, 'active': u.active,
             'clinical_authority': u.clinical_authority, 'assigned': used.get(u.id, 0),
             'capacity': CAPACITY, 'available': max(0, CAPACITY - used.get(u.id, 0)) if u.active else 0}
            for u in db.scalars(select(User).where(User.role == 'ENCADRANT').order_by(User.id))]


def _allocate(db, pid, target=None, actor=None):
    person = db.get(Pilgrim, pid)
    if not person:
        raise HTTPException(404, 'Pilgrim not found')
    old = db.scalar(select(SupervisorAssignment).where(SupervisorAssignment.pilgrim_id == pid))
    if target is None and old and db.get(User, old.supervisor_id).active:
        return {'status': 'assigned', 'supervisor_id': old.supervisor_id, 'pilgrim_id': pid}
    if target is not None and old and old.supervisor_id == target:
        owner = db.get(User, target)
        if owner and owner.active and owner.role == 'ENCADRANT':
            return {'status': 'assigned', 'supervisor_id': target, 'pilgrim_id': pid}
        raise HTTPException(422, 'An active supervisor is required')
    used = counts(db)
    supervisors = list(db.scalars(select(User).where(User.role == 'ENCADRANT', User.active == True).order_by(User.id)))
    if target is not None:
        candidates = [u for u in supervisors if u.id == target]
        if not candidates:
            raise HTTPException(422, 'An active supervisor is required')
        if used.get(target, 0) >= CAPACITY:
            raise HTTPException(409, 'Supervisor capacity is 49; choose another supervisor')
    else:
        candidates = sorted((u for u in supervisors if used.get(u.id, 0) < CAPACITY), key=lambda u: (used.get(u.id, 0), u.id))
    waiting = db.scalar(select(WaitingEntry).where(WaitingEntry.pilgrim_id == pid))
    if not candidates:
        if old:
            # Explicit auto-reassignment never abandons a currently active owner.
            owner = db.get(User, old.supervisor_id)
            if owner.active:
                return {'status': 'assigned', 'supervisor_id': old.supervisor_id, 'pilgrim_id': pid}
            db.delete(old)
        if not waiting:
            db.add(WaitingEntry(pilgrim_id=pid))
            notify_admins(db, 'waiting_queue', 'حاج في قائمة الانتظار', person.name, pilgrim_id=pid)
            audit(db, actor, 'WAITING_QUEUED', pid)
        flush(db)
        return {'status': 'waiting', 'supervisor_id': None, 'pilgrim_id': pid}
    chosen = candidates[0]
    previous = old.supervisor_id if old else None
    if old:
        old.supervisor_id = chosen.id
    else:
        db.add(SupervisorAssignment(pilgrim_id=pid, supervisor_id=chosen.id))
    if waiting:
        db.delete(waiting)
    flush(db)
    if previous != chosen.id:
        notify(db, 'staff', chosen.id, 'pilgrim_assigned', 'حاج جديد ضمن إشرافك', person.name, pilgrim_id=pid)
        notify(db, 'pilgrim', pid, 'supervisor_assigned', 'تم تعيين المشرف', chosen.name, supervisor_id=chosen.id)
        audit(db, actor, 'SUPERVISOR_ASSIGNED', pid, supervisor_id=chosen.id, previous_supervisor_id=previous)
    return {'status': 'assigned', 'supervisor_id': chosen.id, 'pilgrim_id': pid}


def promote(db, actor=None, *, locked=False):
    if not locked:
        allocation_lock(db)
    promoted = 0
    for entry in list(db.scalars(select(WaitingEntry).order_by(WaitingEntry.queued_at, WaitingEntry.id))):
        result = _allocate(db, entry.pilgrim_id, actor=actor)
        if result['status'] == 'waiting':
            break
        promoted += 1
    flush(db)
    return {'promoted': promoted, 'waiting': db.scalar(select(func.count(WaitingEntry.id)))}


def allocate(db, pid, target=None, actor=None, *, locked=False):
    if not locked:
        allocation_lock(db)
    # Existing FIFO entries receive newly available slots before a new auto request.
    if target is None:
        promote(db, actor, locked=True)
    result = _allocate(db, pid, target, actor)
    promote(db, actor, locked=True)
    return result


def rebalance_deactivated(db, user, actor):
    # Caller has acquired the allocation lock before changing active state.
    promote(db, actor, locked=True)
    ids = list(db.scalars(select(SupervisorAssignment.pilgrim_id).where(SupervisorAssignment.supervisor_id == user.id).order_by(SupervisorAssignment.pilgrim_id)))
    for pid in ids:
        _allocate(db, pid, actor=actor)
    flush(db)
