"""Explicit projections for the authenticated pilgrim."""
from datetime import timedelta, timezone
from zoneinfo import ZoneInfo
from sqlalchemy import select, func
from backend.models import (User, SupervisorAssignment, WaitingEntry, Session, SessionReport,
    Exercise, JourneySession, JourneyReport, SessionEvent, IndividualProgram, LibraryItem,
    QuestionnaireResponse, Notification, Alert, AlertEvent, Assessment, AssessmentResult, utcnow)
from backend.api.enrollment import mobile_cohort
from backend.api.routes import record
from backend.rules.engine import CONFIG
from backend.services.mobile_schedule import calendar, effective_status, available_actions
from backend.services.platform_notifications import settings
from backend.services.platform_content import item_record
from backend.services.platform_journeys import compare


def questionnaire_items(db, pid):
    latest = {r.questionnaire_version_id: r for r in db.scalars(select(QuestionnaireResponse)
              .where(QuestionnaireResponse.pilgrim_id == pid).order_by(QuestionnaireResponse.id))}
    items = []
    for item in db.scalars(select(LibraryItem).where(LibraryItem.kind == 'questionnaires',
                          LibraryItem.archived == False).order_by(LibraryItem.id)):
        value = item_record(db, item)
        if value['definition']['active']:
            submitted = latest.get(value['current_version_id'])
            value['latest_submission'] = ({'id': submitted.id, 'answers': submitted.answers,
                'created_at': submitted.created_at} if submitted else None)
            items.append(value)
    return items


def legacy_session(db, person, row, parent=None):
    exercise = db.get(Exercise, row.exercise_id)
    when, zone = calendar(db, row, parent)
    report = db.scalar(select(SessionReport).where(SessionReport.session_id == row.id))
    instructions = row.instructions or exercise.instructions or ''
    prescription = {'key': '0', 'name': exercise.name_ar or exercise.name, 'instructions': instructions,
                    'parameters': {}, 'exercise_definition': {'instructions': instructions,
                    'measurements': [], 'media': []}, 'rest_seconds': None}
    if parent:
        index = parent.legacy_session_ids.index(row.id)
        prescription = parent.prescription[index]
    elif row.target_seconds is not None:
        prescription['exercise_definition']['measurements'] = [{'key': 'duration', 'label': 'المدة',
             'type': 'timer', 'unit': 'ثانية', 'mode': 'fixed', 'value': row.target_seconds}]
        prescription['parameters']['duration'] = row.target_seconds
    return {'id': row.id, 'ref': {'source': 'legacy', 'id': row.id}, 'name': prescription['name'],
            'scheduled_at': when, 'schedule_timezone': zone.key, 'status': effective_status(db, row),
            'actions': available_actions(db, person, row, parent=parent), 'events': [],
            'prescription': [prescription], 'report': record(report) if report else None}


def session_items(db, person):
    children = {s.id: s for s in db.scalars(select(Session).where(Session.pilgrim_id == person.id))}
    items = []
    for row in db.scalars(select(JourneySession).where(JourneySession.pilgrim_id == person.id)):
        legacy = [children.pop(sid) for sid in row.legacy_session_ids if sid in children]
        when, zone = calendar(db, row)
        status = effective_status(db, row)
        report = db.scalar(select(JourneyReport).where(JourneyReport.session_id == row.id))
        value = {**record(row), 'ref': {'source': 'journey', 'id': row.id}, 'status': status,
                 'scheduled_at': when, 'schedule_timezone': zone.key, 'actions': available_actions(db, person, row),
                 'pilgrim_name': person.name, 'missed': when.date() < utcnow().astimezone(zone).date()
                     and status in ('planned', 'resting', 'paused'),
                 'report': record(report) if report else None,
                 'events': [{'id': e.id, 'type': e.type, 'seconds': e.seconds, 'created_at': e.created_at}
                            for e in db.scalars(select(SessionEvent).where(SessionEvent.session_id == row.id)
                                               .order_by(SessionEvent.id))]}
        if not report and any(s.status in ('completed', 'stopped') for s in legacy):
            value['partial_legacy'] = [legacy_session(db, person, child, row) for child in legacy]
        items.append(value)
    items.extend(legacy_session(db, person, s) for s in children.values())
    return sorted(items, key=lambda s: (s['scheduled_at'], s['ref']['source'], s['id']))


def pilgrim_alert(db, alert):
    actions = list(db.scalars(select(AlertEvent.action).where(AlertEvent.alert_id == alert.id)
                              .order_by(AlertEvent.id)))
    state = 'resolved' if alert.status == 'closed' else (
        {'acknowledge': 'acknowledged', 'escalate': 'escalated'}.get(actions[-1], 'open') if actions else 'open')
    return {'id': alert.id, 'state': state, 'acknowledged': 'acknowledge' in actions, 'rule': alert.rule}


def overview(db, person):
    result = {'id': person.id, 'name': person.name, 'consent': person.consent}
    if not person.consent:
        return result
    now = utcnow()
    zone = ZoneInfo(settings(db)['timezone'])
    supervisor = db.scalar(select(User).join(SupervisorAssignment, SupervisorAssignment.supervisor_id == User.id)
        .where(SupervisorAssignment.pilgrim_id == person.id, User.active == True))
    cohort = mobile_cohort(db, person.id)
    waiting = db.scalar(select(WaitingEntry.id).where(WaitingEntry.pilgrim_id == person.id))
    cohort_support = bool(cohort and cohort['supervisors'])
    assignment = {'status': 'assigned' if supervisor else 'waiting' if waiting else 'cohort' if cohort_support else 'unassigned',
                  'cohort_support': cohort_support,
                  'name': supervisor.name if supervisor else None, 'cohort': cohort}
    program = db.scalar(select(IndividualProgram).where(IndividualProgram.pilgrim_id == person.id,
        IndividualProgram.status.in_(['active', 'completed'])).order_by(IndividualProgram.id.desc()).limit(1))
    projected = None
    if program:
        projected = {'id': program.id, 'name': program.name, 'start_date': program.start_date,
                     'status': program.status, 'rest_dates': [program.start_date + timedelta(days=d['day'] - 1)
                        for d in program.definition['days'] if not d['sessions']]}
    today = [s['ref'] for s in session_items(db, person)
             if s['scheduled_at'].date() == now.astimezone(ZoneInfo(s['schedule_timezone'])).date()]
    return {**result, 'suspended': person.suspended, 'server_time': now, 'timezone': zone.key,
            'local_date': now.astimezone(zone).date(), 'assignment': assignment, 'program': projected,
            'today': today, 'assessment_draft': (person.intake or {}).get('assessment_draft'),
            'safety': {'nrs_stop': next(r['nrs_min'] for r in CONFIG['rules'] if r['id'] == 'R4'),
                       'version': CONFIG['version'], 'status': CONFIG['status'], 'demo_only': CONFIG['demo_only'],
                       'danger_signs': CONFIG['danger_signs']},
            'pending_questionnaire_versions': [i['current_version_id'] for i in questionnaire_items(db, person.id)
                                              if i['latest_submission'] is None],
            'unread': db.scalar(select(func.count(Notification.id)).where(Notification.recipient_kind == 'pilgrim',
                                Notification.recipient_id == person.id, Notification.read_at.is_(None))),
            'alerts': [pilgrim_alert(db, a) for a in db.scalars(select(Alert).where(Alert.pilgrim_id == person.id,
                      Alert.rule.in_(['STOP','R4','HELP'])).order_by(Alert.id.desc()))]}


def progress(db, person, cycle, counts):
    cycles = list(db.scalars(select(AssessmentResult.cycle).where(AssessmentResult.pilgrim_id == person.id).distinct().order_by(AssessmentResult.cycle.desc())))
    latest = cycles[0] if cycles else None
    comparison = compare(db, person.id, cycle or latest or 1)
    for phase in ('initial', 'final'):
        identifier = comparison[phase + '_id']
        when = db.get(AssessmentResult, identifier).created_at if identifier else None
        comparison[phase + '_at'] = when.replace(tzinfo=timezone.utc) if when and when.tzinfo is None else when
    older = [{'phase': a.phase, 'results': a.results, 'created_at': a.created_at} for a in db.scalars(
        select(Assessment).where(Assessment.pilgrim_id == person.id).order_by(Assessment.id))]
    return {'counts': counts, 'comparison': comparison, 'cycles': cycles, 'legacy_assessments': older}
