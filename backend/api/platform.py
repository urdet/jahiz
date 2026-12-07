from backend.core.security import can_create_exercises
"""Additive, authenticated admin/supervisor APIs. Legacy mobile contracts remain intact."""
import copy
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.orm import Session as DBSession
from backend.core.database import get_db, flush
from backend.core.security import staff, admin, principal, passwords
from backend.api.routes import record, commit, mobile_access
from backend.models import (User, Pilgrim, SupervisorAssignment, Assessment, Session, SessionReport,
    Alert, Intervention, AuditLog, DailyCheckin, utcnow, LibraryItem, LibraryVersion,
    QuestionnaireResponse, AssessmentResult, CategoryDecision, IndividualProgram, JourneySession,
    SessionEvent, JourneyReport, WaitingEntry, PlatformSetting, AlertEvent, Message,
    Notification, NotificationDelivery)
from backend.schemas.platform import (LibraryCreate, LibraryUpdate, Named, Note, Assignment,
    SupervisorCreate, SupervisorUpdate, QuestionnaireSubmit, AssessmentSubmit, CategorySelect,
    ProgramCreate, ProgramUpdate, Complete, EventIn, JourneyReportIn, AlertAction,
    MessageIn, MobileMessageIn, SettingsIn)
from backend.schemas import StrictModel
from pydantic import Field
from backend.services.workflow import scope, access, audit, execute
from backend.services.allocation import (allocate, allocation_lock, capacity_rows, promote,
    rebalance_deactivated)
from backend.services.platform_content import (KINDS, CLINICAL_KINDS, require_kind, latest,
    version, validate_definition, item_record, add_version, validate_answers, validate_parameters)
from backend.services.platform_notifications import (settings, DEFAULT_SETTINGS, notify,
    notify_admins, notify_responsible)
from backend.services.mobile_writes import mobile_write, receipt_key
from backend.services.mobile_schedule import effective_status, available_actions, calendar
from backend.services import mobile_views
from backend.services.platform_journeys import compare, suggestions, generate_sessions, resolve_program_approvals

router = APIRouter(prefix='/platform', tags=['Preparation platform'])


def scoped_ids(db, user):
    return list(db.scalars(scope(db, user).with_only_columns(Pilgrim.id)))


def locked_person(db, user, pid):
    access(db, user, pid)
    return db.scalar(select(Pilgrim).where(Pilgrim.id == pid).with_for_update().execution_options(populate_existing=True))


def get_item(db, kind, item_id, lock=False):
    require_kind(kind)
    q = select(LibraryItem).where(LibraryItem.id == item_id, LibraryItem.kind == kind)
    row = db.scalar(q.with_for_update() if lock else q)
    if not row:
        raise HTTPException(404, 'Library item not found')
    return row


def approval_guard(user, kind, status):
    if status == 'approved' and kind in CLINICAL_KINDS and not user.clinical_authority:
        raise HTTPException(403, 'Explicit professional authority is required to approve this content')


def supervisor_record(db, pid):
    u = db.scalar(select(User).join(SupervisorAssignment, SupervisorAssignment.supervisor_id == User.id)
                  .where(SupervisorAssignment.pilgrim_id == pid))
    return {'id': u.id, 'name': u.name, 'email': u.email, 'active': u.active} if u else None


def program_record(db, row):
    result = record(row)
    sessions = list(db.scalars(select(JourneySession).where(JourneySession.program_id == row.id)))
    result['total_sessions'] = len(sessions)
    result['completed_sessions'] = sum(effective_session_status(db, s) == 'completed' for s in sessions)
    return result


def effective_session_status(db, row):
    return effective_status(db, row)


def session_record(db, row):
    result = record(row)
    result['status'] = effective_session_status(db, row)
    when, zone = calendar(db, row)
    result['scheduled_at'] = when
    result['missed'] = result['status'] in ('planned', 'paused', 'resting') and when.date() < utcnow().astimezone(zone).date()
    result['events'] = [record(e) for e in db.scalars(select(SessionEvent).where(SessionEvent.session_id == row.id).order_by(SessionEvent.id))]
    report = db.scalar(select(JourneyReport).where(JourneyReport.session_id == row.id))
    result['report'] = record(report) if report else None
    p = db.get(Pilgrim, row.pilgrim_id)
    result['pilgrim_name'] = p.name
    return result


def alert_record(db, alert):
    events = list(db.scalars(select(AlertEvent).where(AlertEvent.alert_id == alert.id).order_by(AlertEvent.id)))
    state = 'resolved' if alert.status == 'closed' else {'acknowledge': 'acknowledged', 'escalate': 'escalated'}.get(events[-1].action, 'open') if events else 'resolved' if alert.status == 'closed' else 'open'
    return {**record(alert), 'lifecycle_status': state,
            'pilgrim_name': db.get(Pilgrim, alert.pilgrim_id).name,
            'session_id': alert.ai.get('journey_session_id'),
            'exercise_version_id': alert.ai.get('exercise_version_id'),
            'events': [record(e) for e in events],
            'interventions': [record(i) for i in db.scalars(select(Intervention).where(Intervention.alert_id == alert.id))]}


def session_counts(db, pid):
    """A grouped journey session is one session, even with many legacy exercise rows."""
    journeys = list(db.scalars(select(JourneySession).where(JourneySession.pilgrim_id == pid)))
    bridged = {sid for row in journeys for sid in row.legacy_session_ids}
    unbridged = [s for s in db.scalars(select(Session).where(Session.pilgrim_id == pid)) if s.id not in bridged]
    result = dict(completed=0, total=0, interrupted=0, missed=0, due=0)
    now = utcnow()
    for row in [*journeys, *unbridged]:
        status = effective_status(db, row)
        when, zone = calendar(db, row)
        result['total'] += 1
        result['completed'] += status == 'completed'
        result['interrupted'] += status == 'interrupted'
        result['missed'] += status in ('planned', 'paused', 'resting') and when.date() < now.astimezone(zone).date()
        result['due'] += when <= now
    return result


def summary(db, person):
    supervisor = supervisor_record(db, person.id)
    decision = db.scalar(select(CategoryDecision).where(CategoryDecision.pilgrim_id == person.id).order_by(CategoryDecision.id.desc()).limit(1))
    program = db.scalar(select(IndividualProgram).where(IndividualProgram.pilgrim_id == person.id).order_by(IndividualProgram.id.desc()).limit(1))
    session_metrics = session_counts(db, person.id)
    alerts = list(db.scalars(select(Alert).where(Alert.pilgrim_id == person.id, Alert.status == 'open')))
    category = None
    if decision:
        category = {'id': decision.category_id, 'name': db.get(LibraryVersion, decision.category_version_id).name,
                    'version_id': decision.category_version_id}
    return {**record(person), 'supervisor_id': supervisor['id'] if supervisor else None,
            'supervisor_name': supervisor['name'] if supervisor else None,
            'category': category, 'program': record(program) if program else None,
            'waiting': db.scalar(select(WaitingEntry.id).where(WaitingEntry.pilgrim_id == person.id)) is not None,
            'completed': session_metrics['completed'], 'total': session_metrics['total'],
            'interrupted': session_metrics['interrupted'], 'missed': session_metrics['missed'],
            'due_sessions': session_metrics['due'],
            'open_alerts': len(alerts), 'priority': 'critical' if any(a.priority == 'critical' for a in alerts) else 'high' if alerts else 'low',
            'has_initial_assessment': bool(db.scalar(select(AssessmentResult.id).where(AssessmentResult.pilgrim_id == person.id, AssessmentResult.phase == 'initial')) or db.scalar(select(Assessment.id).where(Assessment.pilgrim_id == person.id, Assessment.phase == 'T0')))}


@router.get('/library/{kind}')
def library_list(kind: str, q: str = '', archived: bool = False, user=Depends(staff), db: DBSession = Depends(get_db)):
    require_kind(kind)
    query = select(LibraryItem).where(LibraryItem.kind == kind, LibraryItem.archived == archived).order_by(LibraryItem.id.desc())
    if q:
        query = query.where(LibraryItem.name.ilike('%' + q[:180] + '%'))
    items = [item_record(db, i) for i in db.scalars(query)]
    return {'items': items, 'total': len(items)}


@router.get('/library/{kind}/{item_id}')
def library_detail(kind: str, item_id: int, user=Depends(staff), db: DBSession = Depends(get_db)):
    return item_record(db, get_item(db, kind, item_id))


@router.post('/library/{kind}')
def library_create(kind: str, body: LibraryCreate, user=Depends(staff), db: DBSession = Depends(get_db)):
    require_kind(kind)
    if user.role != 'ADMIN' and (kind != 'exercises' or not can_create_exercises(user)):
        raise HTTPException(403, 'Exercise creation requires a delegated supervisor or administrator')
    if user.role != 'ADMIN' and body.validation_status != 'pending':
        raise HTTPException(422, 'New exercises must be submitted for professional review')
    approval_guard(user, kind, body.validation_status)
    definition = validate_definition(db, kind, body.definition)
    item = LibraryItem(kind=kind, name=body.name)
    db.add(item)
    flush(db)
    add_version(db, item, user.id, definition, body.validation_status)
    audit(db, user.id, 'LIBRARY_CREATED', library_id=item.id, kind=kind)
    commit(db)
    return item_record(db, item)


@router.patch('/library/{kind}/{item_id}')
def library_update(kind: str, item_id: int, body: LibraryUpdate, user=Depends(admin), db: DBSession = Depends(get_db)):
    item = get_item(db, kind, item_id, True)
    if item.revision != body.revision:
        raise HTTPException(409, 'Library item changed; reload before editing')
    old = latest(db, item)
    definition = validate_definition(db, kind, body.definition) if body.definition is not None else old.definition
    # Any definition change invalidates prior approval. An explicit new approval must be authorized.
    status = body.validation_status or ('pending' if body.definition is not None else old.validation_status)
    if status == 'approved' and (body.definition is not None or body.validation_status is not None):
        approval_guard(user, kind, status)
    if body.name is not None:
        item.name = body.name
    if body.archived is not None:
        item.archived = body.archived
    item.revision += 1
    add_version(db, item, user.id, definition, status)
    audit(db, user.id, 'LIBRARY_VERSION_CREATED', library_id=item.id, kind=kind, revision=item.revision)
    commit(db)
    return item_record(db, item)


@router.get('/library/{kind}/{item_id}/versions')
def library_versions(kind: str, item_id: int, user=Depends(staff), db: DBSession = Depends(get_db)):
    get_item(db, kind, item_id)
    return {'items': [record(v) for v in db.scalars(select(LibraryVersion).where(LibraryVersion.library_id == item_id).order_by(LibraryVersion.version.desc()))]}


@router.post('/library/{kind}/{item_id}/duplicate')
def library_duplicate(kind: str, item_id: int, body: Named, user=Depends(admin), db: DBSession = Depends(get_db)):
    source = get_item(db, kind, item_id)
    item = LibraryItem(kind=kind, name=body.name)
    db.add(item)
    flush(db)
    add_version(db, item, user.id, latest(db, source).definition, 'pending')
    audit(db, user.id, 'LIBRARY_DUPLICATED', library_id=item.id, source_id=source.id)
    commit(db)
    return item_record(db, item)


@router.post('/library/{kind}/{item_id}/approve')
def library_approve(kind: str, item_id: int, body: Note, user=Depends(staff), db: DBSession = Depends(get_db)):
    item = get_item(db, kind, item_id, True)
    if kind in CLINICAL_KINDS:
        approval_guard(user, kind, 'approved')
    elif user.role != 'ADMIN':
        raise HTTPException(403, 'Administrator required')
    old = latest(db, item)
    if kind == 'assessments':
        for exercise in old.definition['items']:
            if version(db, exercise['exercise_version_id'], 'exercises', usable=True).validation_status != 'approved':
                raise HTTPException(409, 'Assessment exercises require professional approval')
    item.revision += 1
    add_version(db, item, user.id, old.definition, 'approved', body.note)
    audit(db, user.id, 'LIBRARY_APPROVED', library_id=item.id, kind=kind, note=body.note)
    commit(db)
    return item_record(db, item)


@router.get('/supervisors')
def supervisors(user=Depends(admin), db: DBSession = Depends(get_db)):
    return {'items': capacity_rows(db)}


@router.post('/supervisors')
def supervisor_create(body: SupervisorCreate, user=Depends(admin), db: DBSession = Depends(get_db)):
    allocation_lock(db)
    row = User(name=body.name, email=body.email.lower(), password_hash=passwords.hash(body.password),
               role='ENCADRANT', active=True, clinical_authority=body.clinical_authority)
    db.add(row)
    flush(db)
    audit(db, user.id, 'SUPERVISOR_CREATED', target_id=row.id, clinical_authority=row.clinical_authority)
    promote(db, user.id, locked=True)
    commit(db)
    return next(u for u in capacity_rows(db) if u['id'] == row.id)


@router.patch('/supervisors/{uid}')
def supervisor_update(uid: int, body: SupervisorUpdate, user=Depends(admin), db: DBSession = Depends(get_db)):
    allocation_lock(db)
    row = db.get(User, uid)
    if not row or row.role != 'ENCADRANT':
        raise HTTPException(404, 'Supervisor not found')
    for key, value in body.model_dump(exclude_none=True).items():
        if key == 'password': row.password_hash = passwords.hash(value)
        else: setattr(row, key, value.lower() if key == 'email' else value)
    flush(db)
    if not row.active:
        rebalance_deactivated(db, row, user.id)
    else:
        promote(db, user.id, locked=True)
    audit(db, user.id, 'SUPERVISOR_UPDATED', target_id=row.id, fields=list(body.model_fields_set))
    commit(db)
    return next(u for u in capacity_rows(db) if u['id'] == row.id)


@router.get('/supervisors/{uid}/pilgrims')
def supervisor_pilgrims(uid: int, user=Depends(admin), db: DBSession = Depends(get_db)):
    people = db.scalars(select(Pilgrim).join(SupervisorAssignment).where(SupervisorAssignment.supervisor_id == uid))
    return {'items': [summary(db, p) for p in people]}


@router.post('/assignments')
def assignment(body: Assignment, user=Depends(admin), db: DBSession = Depends(get_db)):
    result = allocate(db, body.pilgrim_id, body.supervisor_id, user.id)
    commit(db)
    return result


@router.get('/waiting')
def waiting(user=Depends(admin), db: DBSession = Depends(get_db)):
    rows = [{**record(w), 'name': db.get(Pilgrim, w.pilgrim_id).name} for w in db.scalars(select(WaitingEntry).order_by(WaitingEntry.queued_at, WaitingEntry.id))]
    return {'items': rows, 'total': len(rows)}


@router.post('/waiting/promote')
def promote_waiting(user=Depends(admin), db: DBSession = Depends(get_db)):
    result = promote(db, user.id)
    commit(db)
    return result


@router.get('/pilgrims')
def pilgrim_list(q: str = '', status: str = '', supervisor_id: int | None = None,
                 user=Depends(staff), db: DBSession = Depends(get_db)):
    query = scope(db, user).order_by(Pilgrim.id.desc())
    if supervisor_id is not None:
        if user.role != 'ADMIN':
            raise HTTPException(403, 'Administrator required for supervisor filter')
        query = query.where(Pilgrim.id.in_(select(SupervisorAssignment.pilgrim_id).where(SupervisorAssignment.supervisor_id == supervisor_id)))
    if q:
        query = query.where(Pilgrim.name.ilike('%' + q[:180] + '%') | Pilgrim.city.ilike('%' + q[:180] + '%'))
    items = [summary(db, p) for p in db.scalars(query)]
    if status == 'waiting': items = [i for i in items if i['waiting']]
    elif status == 'suspended': items = [i for i in items if i['suspended']]
    elif status == 'attention': items = [i for i in items if i['open_alerts'] or i['missed']]
    elif status == 'pending_assessment': items = [i for i in items if not i['has_initial_assessment']]
    elif status == 'pending_program': items = [i for i in items if not i['program']]
    elif status in ('active', 'completed'): items = [i for i in items if i['program'] and i['program']['status'] == status]
    elif status:
        raise HTTPException(422, 'Unknown directory status filter')
    return {'items': items, 'total': len(items)}


class PilgrimCreate(StrictModel):
    name: str = Field(min_length=2, max_length=100)
    age: int = Field(ge=18, le=100)
    city: str = Field(min_length=2, max_length=100)
    supervisor_id: int | None = Field(default=None, gt=0)


class PilgrimUpdate(StrictModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    age: int | None = Field(default=None, ge=18, le=100)
    city: str | None = Field(default=None, min_length=2, max_length=100)


@router.post('/pilgrims')
def pilgrim_create(body: PilgrimCreate, user=Depends(admin), db: DBSession = Depends(get_db)):
    allocation_lock(db)
    row = Pilgrim(**body.model_dump(exclude={'supervisor_id'}))
    db.add(row)
    flush(db)
    allocation = allocate(db, row.id, body.supervisor_id, user.id, locked=True)
    audit(db, user.id, 'PILGRIM_CREATED', row.id)
    commit(db)
    return {**summary(db, row), 'allocation': allocation}


@router.patch('/pilgrims/{pid}')
def pilgrim_update(pid: int, body: PilgrimUpdate, user=Depends(staff), db: DBSession = Depends(get_db)):
    row = locked_person(db, user, pid)
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(row, key, value)
    audit(db, user.id, 'PILGRIM_UPDATED', pid, fields=list(body.model_fields_set))
    commit(db)
    return summary(db, row)


@router.get('/pilgrims/{pid}')
def pilgrim_detail(pid: int, user=Depends(staff), db: DBSession = Depends(get_db)):
    person = access(db, user, pid)
    programs = list(db.scalars(select(IndividualProgram).where(IndividualProgram.pilgrim_id == pid).order_by(IndividualProgram.id.desc())))
    assessments = list(db.scalars(select(AssessmentResult).where(AssessmentResult.pilgrim_id == pid).order_by(AssessmentResult.cycle, AssessmentResult.id)))
    sessions = list(db.scalars(select(JourneySession).where(JourneySession.pilgrim_id == pid).order_by(JourneySession.scheduled_at)))
    return {'pilgrim': summary(db, person), 'supervisor': supervisor_record(db, pid),
            'questionnaire_responses': [{**record(r),
                'questionnaire_name': db.get(LibraryVersion, r.questionnaire_version_id).name,
                'version': db.get(LibraryVersion, r.questionnaire_version_id).version}
                for r in db.scalars(select(QuestionnaireResponse).where(QuestionnaireResponse.pilgrim_id == pid).order_by(QuestionnaireResponse.id.desc()))],
            'assessment_results': [{**record(a),
                'assessment_name': db.get(LibraryVersion, a.assessment_version_id).name,
                'version': db.get(LibraryVersion, a.assessment_version_id).version} for a in assessments],
            'legacy_assessments': [record(a) for a in db.scalars(select(Assessment).where(Assessment.pilgrim_id == pid))],
            'category_decisions': [{**record(c), 'name': db.get(LibraryVersion, c.category_version_id).name, 'default_template_id': db.get(LibraryVersion, c.category_version_id).definition.get('default_template_id')} for c in db.scalars(select(CategoryDecision).where(CategoryDecision.pilgrim_id == pid).order_by(CategoryDecision.id.desc()))],
            'programs': [program_record(db, p) for p in programs],
            'sessions': [session_record(db, s) for s in sessions],
            'legacy_sessions': [record(s) for s in db.scalars(select(Session).where(Session.pilgrim_id == pid))],
            'reports': [record(r) for r in db.scalars(select(JourneyReport).join(JourneySession).where(JourneySession.pilgrim_id == pid).order_by(JourneyReport.id))],
            'checkins': [record(c) for c in db.scalars(select(DailyCheckin).where(DailyCheckin.pilgrim_id == pid).order_by(DailyCheckin.id.desc()))],
            'legacy_reports': [record(r) for r in db.scalars(select(SessionReport).join(Session).where(Session.pilgrim_id == pid).order_by(SessionReport.id))],
            'alerts': [alert_record(db, a) for a in db.scalars(select(Alert).where(Alert.pilgrim_id == pid).order_by(Alert.id.desc()))],
            'messages': [record(m) for m in db.scalars(select(Message).where(Message.pilgrim_id == pid).order_by(Message.id))],
            'comparison': compare(db, pid, max([a.cycle for a in assessments], default=1))}


@router.get('/overview')
def overview(user=Depends(staff), db: DBSession = Depends(get_db)):
    items = [summary(db, p) for p in db.scalars(scope(db, user))]
    ids = [p['id'] for p in items]
    programs = list(db.scalars(select(IndividualProgram).where(IndividualProgram.pilgrim_id.in_(ids))))
    completed = sum(p['completed'] for p in items)
    total = sum(p['total'] for p in items)
    due = sum(p['due_sessions'] for p in items)
    capacities = capacity_rows(db)
    if user.role != 'ADMIN': capacities = [c for c in capacities if c['id'] == user.id]
    return {'metrics': {'total_pilgrims': len(items), 'total_supervisors': len(capacities),
            'waiting': sum(p['waiting'] for p in items), 'pending_initial': sum(not p['has_initial_assessment'] for p in items),
            'pending_program': sum(not p['program'] for p in items),
            'active_programs': sum(p.status == 'active' for p in programs), 'completed_programs': sum(p.status == 'completed' for p in programs),
            'open_alerts': sum(p['open_alerts'] for p in items), 'completed_sessions': completed,
            'total_sessions': total, 'due_sessions': due,
            'interrupted_sessions': sum(p['interrupted'] for p in items),
            'adherence': round(completed / due * 100, 1) if due else None},
            'capacity': capacities,
            'attention': sorted([p for p in items if p['open_alerts'] or p['missed'] or not p['has_initial_assessment'] or not p['program']], key=lambda p: ({'critical': 0, 'high': 1, 'low': 2}[p['priority']], -p['missed'], p['id']))}


def submit_questionnaire(db, person, body, author=None):
    if not person.consent:
        raise HTTPException(409, 'Consent is required')
    v = version(db, body.questionnaire_version_id, 'questionnaires', usable=True)
    item = db.get(LibraryItem, v.library_id)
    if latest(db, item).id != v.id:
        raise HTTPException(409, 'Questionnaire version changed; reload the active form')
    validate_answers(v.definition, body.answers)
    row = QuestionnaireResponse(pilgrim_id=person.id, questionnaire_version_id=v.id,
          answers=copy.deepcopy(body.answers), definition_snapshot=copy.deepcopy(v.definition), author_id=author)
    db.add(row)
    audit(db, author, 'QUESTIONNAIRE_SUBMITTED', person.id, questionnaire_version_id=v.id)
    return row


@router.post('/pilgrims/{pid}/questionnaire-responses')
def questionnaire_submit(pid: int, body: QuestionnaireSubmit, user=Depends(staff), db: DBSession = Depends(get_db)):
    row = submit_questionnaire(db, locked_person(db, user, pid), body, user.id)
    commit(db)
    return record(row)


@router.post('/pilgrims/{pid}/assessments')
def assessment_submit(pid: int, body: AssessmentSubmit, user=Depends(staff), db: DBSession = Depends(get_db)):
    if not user.clinical_authority:
        raise HTTPException(403, 'Explicit professional authority is required to record an assessment')
    person = locked_person(db, user, pid)
    if not person.consent:
        raise HTTPException(409, 'Consent is required')
    v = version(db, body.assessment_version_id, 'assessments', usable=True)
    if v.validation_status != 'approved':
        raise HTTPException(409, 'Assessment definition requires professional approval')
    if v.definition['phase'] != body.phase:
        raise HTTPException(422, 'Assessment phase does not match the selected definition')
    if db.scalar(select(AssessmentResult.id).where(AssessmentResult.pilgrim_id == pid, AssessmentResult.phase == body.phase, AssessmentResult.cycle == body.cycle)):
        raise HTTPException(409, 'This assessment phase is already recorded for this cycle')
    if body.phase == 'final' and not db.scalar(select(AssessmentResult.id).where(AssessmentResult.pilgrim_id == pid, AssessmentResult.phase == 'initial', AssessmentResult.cycle == body.cycle)):
        raise HTTPException(409, 'Record the initial assessment before the final assessment')
    fields = {i['key']: i for i in v.definition['items']}
    if set(body.results) - fields.keys():
        raise HTTPException(422, 'Unknown assessment exercise key')
    for key, item in fields.items():
        validate_parameters(item['measurements'], body.results.get(key, {}), results=True)
    row = AssessmentResult(pilgrim_id=pid, **body.model_dump(), definition_snapshot=copy.deepcopy(v.definition), author_id=user.id)
    db.add(row)
    audit(db, user.id, 'CONFIGURABLE_ASSESSMENT_RECORDED', pid, phase=body.phase, cycle=body.cycle, version_id=v.id)
    notify_responsible(db, pid, 'assessment_recorded', 'تم تسجيل التقييم', phase=body.phase)
    commit(db)
    return record(row)


@router.get('/pilgrims/{pid}/comparison')
def assessment_comparison(pid: int, cycle: int = Query(default=1, ge=1, le=100), user=Depends(staff), db: DBSession = Depends(get_db)):
    access(db, user, pid)
    return compare(db, pid, cycle)


@router.get('/pilgrims/{pid}/category-suggestions')
def category_suggestions(pid: int, user=Depends(staff), db: DBSession = Depends(get_db)):
    access(db, user, pid)
    return suggestions(db, pid)


@router.post('/pilgrims/{pid}/category')
def category_select(pid: int, body: CategorySelect, user=Depends(staff), db: DBSession = Depends(get_db)):
    locked_person(db, user, pid)
    item = get_item(db, 'categories', body.category_id)
    v = latest(db, item)
    if item.archived or not v.definition.get('active', True) or v.validation_status != 'approved':
        raise HTTPException(409, 'Category requires active professionally approved criteria')
    suggestion = next(s for s in suggestions(db, pid)['items'] if s['category_id'] == item.id)
    row = CategoryDecision(pilgrim_id=pid, category_id=item.id, category_version_id=v.id,
                           reasons=suggestion['reasons'], note=body.note, author_id=user.id)
    db.add(row)
    audit(db, user.id, 'CATEGORY_SELECTED', pid, category_id=item.id, version_id=v.id, note=body.note)
    commit(db)
    return {**record(row), 'name': v.name}


@router.get('/programs')
def program_list(user=Depends(staff), db: DBSession = Depends(get_db)):
    return {'items': [program_record(db, p) for p in db.scalars(select(IndividualProgram).where(IndividualProgram.pilgrim_id.in_(scoped_ids(db, user))).order_by(IndividualProgram.id.desc()))]}


@router.post('/pilgrims/{pid}/programs')
def program_create(pid: int, body: ProgramCreate, user=Depends(staff), db: DBSession = Depends(get_db)):
    access(db, user, pid)
    template = version(db, body.template_version_id, 'templates', usable=True) if body.template_version_id else None
    definition = body.definition if body.definition is not None else template.definition if template else None
    if definition is None:
        raise HTTPException(422, 'Select a template or supply a custom 14-day definition')
    definition = validate_definition(db, 'templates', definition)
    row = IndividualProgram(pilgrim_id=pid, name=body.name, start_date=body.start_date,
                            template_version_id=template.id if template else None,
                            definition=copy.deepcopy(definition), author_id=user.id)
    db.add(row)
    audit(db, user.id, 'INDIVIDUAL_PROGRAM_CREATED', pid, template_version_id=body.template_version_id)
    commit(db)
    return program_record(db, row)


def get_program(db, user, program_id):
    row = db.scalar(select(IndividualProgram).where(IndividualProgram.id == program_id).with_for_update())
    if not row:
        raise HTTPException(404, 'Program not found')
    access(db, user, row.pilgrim_id)
    return row


@router.get('/programs/{program_id}')
def program_detail(program_id: int, user=Depends(staff), db: DBSession = Depends(get_db)):
    return program_record(db, get_program(db, user, program_id))


@router.patch('/programs/{program_id}')
def program_update(program_id: int, body: ProgramUpdate, user=Depends(staff), db: DBSession = Depends(get_db)):
    row = get_program(db, user, program_id)
    if row.status != 'draft' or row.revision != body.revision:
        raise HTTPException(409, 'Only the current draft can be edited')
    if body.name is not None: row.name = body.name
    if body.start_date is not None: row.start_date = body.start_date
    if body.definition is not None: row.definition = validate_definition(db, 'templates', body.definition)
    row.revision += 1
    audit(db, user.id, 'INDIVIDUAL_PROGRAM_UPDATED', row.pilgrim_id, program_id=row.id, revision=row.revision)
    commit(db)
    return program_record(db, row)


@router.post('/programs/{program_id}/activate')
def program_activate(program_id: int, revision: int | None = None, user=Depends(staff), db: DBSession = Depends(get_db)):
    if not user.clinical_authority:
        raise HTTPException(403, 'يتطلب تفعيل البرنامج تفويضًا مهنيًا صريحًا.')
    row = get_program(db, user, program_id)
    person = locked_person(db, user, row.pilgrim_id)
    if row.status != 'draft':
        raise HTTPException(409, 'هذا البرنامج مفعّل بالفعل أو أُغلق.')
    if revision is not None and row.revision != revision:
        raise HTTPException(409, 'تغيّرت المسودة بعد حفظها. راجع آخر نسخة قبل التفعيل.')
    if not person.consent or person.suspended:
        raise HTTPException(409, 'يتطلب التفعيل موافقة الحاج وألا تكون التمارين معلّقة في ملفه.')
    if row.start_date < date.today():
        raise HTTPException(409, 'تاريخ بداية البرنامج في الماضي. اختر اليوم أو تاريخًا لاحقًا ثم أعد التفعيل.')
    if db.scalar(select(IndividualProgram.id).where(IndividualProgram.pilgrim_id == person.id, IndividualProgram.status == 'active')):
        raise HTTPException(409, 'أتمم البرنامج النشط لهذا الحاج قبل تفعيل برنامج آخر.')
    validate_definition(db, 'templates', row.definition)
    row.definition, approval_replacements = resolve_program_approvals(db, row.definition)
    generate_sessions(db, row)
    row.status = 'active'
    row.activated_at = utcnow()
    row.revision += 1
    notify(db, 'pilgrim', person.id, 'program_assigned', 'برنامجك جاهز', row.name, program_id=row.id)
    audit(db, user.id, 'INDIVIDUAL_PROGRAM_ACTIVATED', person.id, program_id=row.id,
          approval_replacements=approval_replacements)
    commit(db)
    return program_record(db, row)


@router.post('/programs/{program_id}/complete')
def program_complete(program_id: int, body: Complete, user=Depends(staff), db: DBSession = Depends(get_db)):
    row = get_program(db, user, program_id)
    if row.status != 'active':
        raise HTTPException(409, 'Only an active program may be completed')
    remaining = [s for s in db.scalars(select(JourneySession).where(JourneySession.program_id == row.id)) if effective_session_status(db, s) not in ('completed', 'interrupted')]
    if remaining:
        raise HTTPException(409, 'Program still has pending sessions')
    if not db.scalar(select(AssessmentResult.id).where(AssessmentResult.pilgrim_id == row.pilgrim_id,
            AssessmentResult.phase == 'final', AssessmentResult.created_at >= row.activated_at)):
        raise HTTPException(409, 'Record a final assessment before completing the program')
    row.status = 'completed'
    row.completed_at = utcnow()
    row.observations = body.observations
    row.revision += 1
    audit(db, user.id, 'INDIVIDUAL_PROGRAM_COMPLETED', row.pilgrim_id, program_id=row.id)
    notify(db, 'pilgrim', row.pilgrim_id, 'program_completed', 'اكتمل برنامج التحضير', row.name, program_id=row.id)
    commit(db)
    return program_record(db, row)


@router.get('/sessions')
def sessions(pilgrim_id: int | None = None, status: str = '', user=Depends(staff), db: DBSession = Depends(get_db)):
    ids = scoped_ids(db, user)
    if pilgrim_id is not None:
        access(db, user, pilgrim_id)
        ids = [pilgrim_id]
    rows = [session_record(db, s) for s in db.scalars(select(JourneySession).where(JourneySession.pilgrim_id.in_(ids)).order_by(JourneySession.scheduled_at))]
    if status == 'missed': rows = [s for s in rows if s['missed']]
    elif status: rows = [s for s in rows if s['status'] == status]
    return {'items': rows}


def get_session(db, sid, pid=None):
    query = select(JourneySession.pilgrim_id).where(JourneySession.id == sid)
    if pid is not None:
        query = query.where(JourneySession.pilgrim_id == pid)
    owner = db.scalar(query)
    if owner is None:
        raise HTTPException(404, 'Session not found')
    # Match mobile_write and safety: dossier first, then session.
    db.scalar(select(Pilgrim.id).where(Pilgrim.id == owner).with_for_update())
    row = db.scalar(select(JourneySession).where(JourneySession.id == sid)
                    .with_for_update().execution_options(populate_existing=True))
    return row


def session_event(db, row, body, author=None):
    person = db.scalar(select(Pilgrim).where(Pilgrim.id == row.pilgrim_id).with_for_update().execution_options(populate_existing=True))
    if not person.consent:
        raise HTTPException(409, 'Consent is required')
    if effective_session_status(db, row) in ('completed', 'interrupted'):
        raise HTTPException(409, 'Session is already finished')
    if body.type == 'resume' and person.suspended:
        raise HTTPException(409, 'Suspension cannot be cleared by resuming a session')
    if body.type != 'interrupt' and calendar(db, row)[0] > utcnow():
        raise HTTPException(409, 'Cannot start, pause or rest a future session')
    if body.type == 'resume' and row.status not in ('paused', 'resting'):
        raise HTTPException(409, 'Only a paused or resting session may resume')
    if body.type == 'rest' and body.seconds is None:
        raise HTTPException(422, 'Rest duration is required')
    row.status = {'pause': 'paused', 'rest': 'resting', 'resume': 'planned', 'interrupt': 'interrupted'}[body.type]
    if body.type == 'interrupt':
        for sid in row.legacy_session_ids:
            old = db.get(Session, sid)
            if old and old.status not in ('completed', 'stopped'): old.status = 'stopped'
        notify_responsible(db, person.id, 'session_interrupted', 'تم إيقاف حصة', body.reason, session_id=row.id)
    event = SessionEvent(session_id=row.id, **body.model_dump(), author_id=author)
    db.add(event)
    audit(db, author, 'SESSION_EVENT', person.id, session_id=row.id, type=body.type, seconds=body.seconds)
    return event


@router.post('/sessions/{sid}/events')
def staff_session_event(sid: int, body: EventIn, user=Depends(staff), db: DBSession = Depends(get_db)):
    row = get_session(db, sid)
    access(db, user, row.pilgrim_id)
    event = session_event(db, row, body, user.id)
    commit(db)
    return record(event)


def session_report(db, row, body, author=None):
    person = db.scalar(select(Pilgrim).where(Pilgrim.id == row.pilgrim_id).with_for_update().execution_options(populate_existing=True))
    if not person.consent:
        raise HTTPException(409, 'Consent is required')
    if db.scalar(select(JourneyReport.id).where(JourneyReport.session_id == row.id)):
        raise HTTPException(409, 'Session report is already recorded')
    if person.suspended:
        raise HTTPException(409, 'Program suspended; contact your supervisor')
    if calendar(db, row)[0] > utcnow():
        raise HTTPException(409, 'Cannot report a future session')
    legacy = [db.get(Session, sid) for sid in row.legacy_session_ids]
    if any(s and db.scalar(select(SessionReport.id).where(SessionReport.session_id == s.id)) for s in legacy):
        raise HTTPException(409, 'Session already has a legacy mobile report')
    expected = {p['key']: p for p in row.prescription}
    if set(body.measurements) - expected.keys():
        raise HTTPException(422, 'Unknown prescribed exercise key')
    for key, prescription in expected.items():
        validate_parameters(prescription['exercise_definition']['measurements'], body.measurements.get(key, {}), results=True)
    report = JourneyReport(session_id=row.id, **body.model_dump())
    db.add(report)
    # One legacy report per journey avoids multiplying progression evidence by exercise count.
    old_report = None
    if legacy:
        old_report = SessionReport(session_id=legacy[0].id, rpe=body.rpe, pain=body.pain,
                                  elapsed_seconds=body.elapsed_seconds, danger_signs=body.danger_signs)
        db.add(old_report)
    flush(db)
    before = set(db.scalars(select(Alert.id).where(Alert.pilgrim_id == person.id)))
    decisions = execute(db, person, actor=author, report=old_report, danger_signs=body.danger_signs, observed_pain=body.pain)
    flush(db)
    row.status = 'interrupted' if body.interrupted or person.suspended or row.status == 'interrupted' else 'completed'
    for old in legacy:
        old.status = 'stopped' if row.status == 'interrupted' else 'completed'
    if body.condition == 'bad' or body.interrupted:
        db.add(Alert(pilgrim_id=person.id, rule='REPORT', priority='high',
               reason='Physical difficulty or session interruption reported; human follow-up requested.',
               action='HUMAN_CONTACT', ai={'journey_session_id': row.id}))
        flush(db)
    for alert in db.scalars(select(Alert).where(Alert.pilgrim_id == person.id, Alert.id.not_in(before))):
        alert.ai = {**alert.ai, 'journey_session_id': row.id,
                    'exercise_version_id': row.prescription[0]['exercise_version_id'] if len(row.prescription) == 1 else None}
        notify_responsible(db, person.id, 'health_alert', 'تقرير يتطلب المتابعة', alert.reason, alert_id=alert.id, session_id=row.id)
    audit(db, author, 'JOURNEY_SESSION_REPORTED', person.id, session_id=row.id, condition=body.condition, interrupted=row.status == 'interrupted')
    return {'report': record(report), 'decisions': decisions, 'suspended': person.suspended}


@router.post('/sessions/{sid}/report')
def staff_session_report(sid: int, body: JourneyReportIn, user=Depends(staff), db: DBSession = Depends(get_db)):
    row = get_session(db, sid)
    access(db, user, row.pilgrim_id)
    result = session_report(db, row, body, user.id)
    commit(db)
    return result


@router.get('/alerts')
def alert_list(user=Depends(staff), db: DBSession = Depends(get_db)):
    rows = list(db.scalars(select(Alert).where(Alert.pilgrim_id.in_(scoped_ids(db, user)))))
    rank = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
    rows.sort(key=lambda a: (a.status != 'open', rank.get(a.priority, 4), -a.id))
    return {'items': [alert_record(db, a) for a in rows]}


@router.post('/alerts/{aid}/actions')
def alert_action(aid: int, body: AlertAction, user=Depends(staff), db: DBSession = Depends(get_db)):
    row = db.scalar(select(Alert).where(Alert.id == aid).with_for_update())
    if not row:
        raise HTTPException(404, 'Alert not found')
    access(db, user, row.pilgrim_id)
    if row.status != 'open':
        raise HTTPException(409, 'Alert is already resolved')
    db.add(AlertEvent(alert_id=aid, author_id=user.id, **body.model_dump()))
    db.add(Intervention(alert_id=aid, author_id=user.id, note=body.note,
                        outcome='resolved' if body.action == 'resolve' else 'contacted'))
    if body.action == 'resolve': row.status = 'closed'
    elif body.action == 'escalate':
        row.priority = 'critical'
        notify_admins(db, 'alert_escalated', 'تنبيه مصعّد', body.note, alert_id=aid, pilgrim_id=row.pilgrim_id)
    audit(db, user.id, 'ALERT_' + body.action.upper(), row.pilgrim_id, alert_id=aid, note=body.note)
    commit(db)
    return alert_record(db, row)


@router.get('/messages')
def messages(pilgrim_id: int | None = None, user=Depends(staff), db: DBSession = Depends(get_db)):
    ids = scoped_ids(db, user)
    if pilgrim_id is not None:
        access(db, user, pilgrim_id)
        ids = [pilgrim_id]
    return {'items': [record(m) for m in db.scalars(select(Message).where(Message.pilgrim_id.in_(ids)).order_by(Message.id))]}


@router.post('/messages')
def message_send(body: MessageIn, user=Depends(staff), db: DBSession = Depends(get_db)):
    access(db, user, body.pilgrim_id)
    row = Message(pilgrim_id=body.pilgrim_id, sender_kind='staff', sender_id=user.id, body=body.body.strip())
    if not row.body:
        raise HTTPException(422, 'Message cannot be blank')
    db.add(row)
    notify(db, 'pilgrim', body.pilgrim_id, 'message', 'رسالة من فريق الإشراف', body.body[:200], sender_id=user.id)
    audit(db, user.id, 'MESSAGE_SENT', body.pilgrim_id)
    commit(db)
    return record(row)


@router.get('/notifications')
def notifications(user=Depends(staff), db: DBSession = Depends(get_db)):
    rows = list(db.scalars(select(Notification).where(Notification.recipient_kind == 'staff', Notification.recipient_id == user.id).order_by(Notification.id.desc())))
    return {'items': [record(n) for n in rows], 'unread': sum(n.read_at is None for n in rows)}


@router.patch('/notifications/{nid}/read')
def notification_read(nid: int, user=Depends(staff), db: DBSession = Depends(get_db)):
    row = db.get(Notification, nid)
    if not row or row.recipient_kind != 'staff' or row.recipient_id != user.id:
        raise HTTPException(404, 'Notification not found')
    row.read_at = row.read_at or utcnow()
    commit(db)
    return record(row)


@router.get('/settings')
def get_settings(user=Depends(staff), db: DBSession = Depends(get_db)):
    return {'settings': settings(db)}


@router.patch('/settings')
def update_settings(body: SettingsIn, user=Depends(admin), db: DBSession = Depends(get_db)):
    if set(body.settings) - DEFAULT_SETTINGS.keys():
        raise HTTPException(422, 'Unknown setting; supervisor capacity is fixed at 49')
    for key, value in body.settings.items():
        valid = True
        if key == 'platform_name': valid = isinstance(value, str) and 1 <= len(value.strip()) <= 180
        elif key == 'contact_email':
            import re
            valid = isinstance(value, str) and len(value) <= 180 and re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value) is not None
        elif key == 'locale': valid = value in ('ar', 'fr', 'en')
        elif key == 'timezone':
            try:
                if not isinstance(value, str): raise ValueError()
                ZoneInfo(value)
            except (ZoneInfoNotFoundError, ValueError): valid = False
        elif key == 'notification_channels': valid = isinstance(value, list) and 'in_app' in value and len(value) <= 3 and all(isinstance(v, str) and v in ('in_app', 'email', 'push') for v in value) and len(set(value)) == len(value)
        elif key == 'session_reminders': valid = isinstance(value, bool)
        if not valid:
            raise HTTPException(422, f'Invalid value for {key}')
        row = db.get(PlatformSetting, key)
        if row:
            row.value = {'value': value}
            row.updated_at = utcnow()
        else: db.add(PlatformSetting(key=key, value={'value': value}))
    audit(db, user.id, 'PLATFORM_SETTINGS_UPDATED', keys=list(body.settings))
    commit(db)
    return {'settings': settings(db)}


@router.get('/delivery-status')
def delivery_status(user=Depends(admin), db: DBSession = Depends(get_db)):
    return {'in_app': 'available', 'external': 'unavailable',
            'reason': 'No external notification provider or credentials are configured; no external deliveries are claimed.',
            'items': [record(d) for d in db.scalars(select(NotificationDelivery).order_by(NotificationDelivery.id.desc()).limit(200))]}


@router.post('/reminders/dispatch')
def dispatch_session_reminders(user=Depends(admin), db: DBSession = Depends(get_db)):
    from backend.services.reminders import dispatch_reminders
    result = dispatch_reminders(db, actor=user.id)
    commit(db)
    return result


def mobile_person(db, p, pid, *, require_consent=True):
    mobile_access(p, pid)
    person = db.get(Pilgrim, pid)
    if not person:
        raise HTTPException(404, 'Pilgrim not found')
    if require_consent and not person.consent:
        raise HTTPException(409, 'Consent is required')
    return person


@router.get('/mobile/{pid}/overview')
def mobile_overview(pid: int, p=Depends(principal), db: DBSession = Depends(get_db)):
    return mobile_views.overview(db, mobile_person(db, p, pid, require_consent=False))


@router.get('/mobile/{pid}/progress')
def mobile_progress(pid: int, cycle: int | None = Query(None, ge=1), p=Depends(principal), db: DBSession = Depends(get_db)):
    person = mobile_person(db, p, pid)
    return mobile_views.progress(db, person, cycle, session_counts(db, pid))


@router.get('/mobile/{pid}/questionnaires')
def mobile_questionnaires(pid: int, p=Depends(principal), db: DBSession = Depends(get_db)):
    mobile_person(db, p, pid)
    return {'items': mobile_views.questionnaire_items(db, pid)}


@router.post('/mobile/{pid}/questionnaire-responses')
@mobile_write
def mobile_questionnaire_submit(pid: int, body: QuestionnaireSubmit, p=Depends(principal), db: DBSession = Depends(get_db), key=Depends(receipt_key)):
    row = submit_questionnaire(db, mobile_person(db, p, pid), body)
    flush(db)
    return record(row)


@router.get('/mobile/{pid}/sessions')
def mobile_sessions(pid: int, p=Depends(principal), db: DBSession = Depends(get_db)):
    return {'items': mobile_views.session_items(db, mobile_person(db, p, pid))}


@router.post('/mobile/{pid}/sessions/{sid}/events')
@mobile_write
def mobile_session_event(pid: int, sid: int, body: EventIn, p=Depends(principal), db: DBSession = Depends(get_db), key=Depends(receipt_key)):
    mobile_person(db, p, pid)
    session = get_session(db, sid, pid)
    if body.type not in available_actions(db, db.get(Pilgrim, pid), session):
        raise HTTPException(409, 'Session action unavailable; refresh the session')
    row = session_event(db, session, body)
    flush(db)
    return record(row)


@router.post('/mobile/{pid}/sessions/{sid}/report')
@mobile_write
def mobile_session_report(pid: int, sid: int, body: JourneyReportIn, p=Depends(principal), db: DBSession = Depends(get_db), key=Depends(receipt_key)):
    mobile_person(db, p, pid)
    session = get_session(db, sid, pid)
    if 'report' not in available_actions(db, db.get(Pilgrim, pid), session):
        raise HTTPException(409, 'Session reporting unavailable; refresh the session')
    result = session_report(db, session, body)
    flush(db)
    return result


@router.get('/mobile/{pid}/messages')
def mobile_messages(pid: int, p=Depends(principal), db: DBSession = Depends(get_db)):
    mobile_person(db, p, pid)
    return {'items': [record(m) for m in db.scalars(select(Message).where(Message.pilgrim_id == pid).order_by(Message.id))]}


@router.post('/mobile/{pid}/messages')
@mobile_write
def mobile_message_send(pid: int, body: MobileMessageIn, p=Depends(principal), db: DBSession = Depends(get_db), key=Depends(receipt_key)):
    person = mobile_person(db, p, pid)
    if not person.consent:
        raise HTTPException(409, 'Consent is required')
    if not body.body.strip():
        raise HTTPException(422, 'Message cannot be blank')
    row = Message(pilgrim_id=pid, sender_kind='pilgrim', sender_id=pid, body=body.body.strip())
    db.add(row)
    notify_responsible(db, pid, 'message', 'رسالة من الحاج', body.body[:200])
    audit(db, None, 'PILGRIM_MESSAGE_SENT', pid)
    flush(db)
    return record(row)


@router.get('/mobile/{pid}/notifications')
def mobile_notifications(pid: int, p=Depends(principal), db: DBSession = Depends(get_db)):
    mobile_person(db, p, pid)
    rows = list(db.scalars(select(Notification).where(Notification.recipient_kind == 'pilgrim', Notification.recipient_id == pid).order_by(Notification.id.desc())))
    return {'items': [record(n) for n in rows], 'unread': sum(n.read_at is None for n in rows)}


@router.patch('/mobile/{pid}/notifications/{nid}/read')
@mobile_write
def mobile_notification_read(pid: int, nid: int, p=Depends(principal), db: DBSession = Depends(get_db), key=Depends(receipt_key)):
    mobile_person(db, p, pid)
    row = db.get(Notification, nid)
    if not row or row.recipient_kind != 'pilgrim' or row.recipient_id != pid:
        raise HTTPException(404, 'Notification not found')
    row.read_at = row.read_at or utcnow()
    flush(db)
    return record(row)
