"""Mobile and staff see the same evidence on isolated synthetic dossiers."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from threading import Barrier

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from backend.api.routes import checkin
from backend.models import (Base, Alert, DailyCheckin, JourneyReport, JourneySession,
    Pilgrim, Session, SessionReport, RuleExecution)
from backend.schemas import CheckinIn
from backend.services.mobile_schedule import available_actions, calendar
from backend.tests.test_platform import consent, definition, exercise, post
from backend.tests.test_workflow import env, auth

MOBILE = '/api/platform/mobile/1'
PILGRIM = auth(1, 'pilgrim')


def test_consent_projection_and_submitted_version(env):
    client, db = env
    assert client.get(MOBILE + '/overview', headers=PILGRIM).json() == {
        'id': 1, 'name': db.get(Pilgrim, 1).name, 'consent': False}
    assert client.get(MOBILE + '/sessions', headers=PILGRIM).status_code == 409
    assert client.get(MOBILE + '/overview', headers=auth(2, 'pilgrim')).status_code == 403
    consent(client)
    form = post(client, '/library/questionnaires', {'name': 'متابعة', 'definition': {'questions': [
        {'key': 'help', 'label': 'مساعدة', 'type': 'boolean'},
        {'key': 'value', 'label': 'عدد', 'type': 'number'}]}})
    vid = form['current_version_id']
    assert vid in client.get(MOBILE + '/overview', headers=PILGRIM).json()['pending_questionnaire_versions']
    answers = {'help': False, 'value': 0}
    post(client, '/pilgrims/1/questionnaire-responses', {'questionnaire_version_id': vid, 'answers': answers}, 2)
    overview = client.get(MOBILE + '/overview', headers=PILGRIM).json()
    assert vid not in overview['pending_questionnaire_versions']
    assert 'email' not in overview['assignment'] and 'intake' not in overview
    item = next(q for q in client.get(MOBILE + '/questionnaires', headers=PILGRIM).json()['items']
                if q['current_version_id'] == vid)
    assert item['latest_submission']['answers'] == answers
    assert 'counts' in client.get(MOBILE + '/progress', headers=PILGRIM).json()


def grouped_session(client, db):
    ex = exercise(client)
    days = definition(ex['current_version_id'])
    session = days['days'][0]['sessions'][0]
    session['time'] = '00:00'
    session['exercises'].append(session['exercises'][0].copy())
    program = post(client, '/pilgrims/1/programs', {'name': 'جلسة متعددة', 'definition': days,
                   'start_date': date.today().isoformat()}, 2)
    post(client, f"/programs/{program['id']}/activate", {}, 2)
    row = db.scalar(select(JourneySession).where(JourneySession.program_id == program['id']))
    row.scheduled_at -= timedelta(days=1)
    for sid in row.legacy_session_ids:
        db.get(Session, sid).scheduled_at -= timedelta(days=1)
    db.commit()
    return row


def test_grouped_projection_partial_bridge_and_stop_receipt(env):
    client, db = env
    consent(client)
    row = grouped_session(client, db)
    def sessions():
        response = client.get(MOBILE + '/sessions', headers=PILGRIM)
        assert response.status_code == 200, response.text
        return response.json()['items']
    grouped = next(s for s in sessions() if s['ref']['source'] == 'journey')
    assert 'start' not in grouped['actions'] and len(grouped['prescription']) == 2
    assert not any(s['ref']['source'] == 'legacy' and s['id'] in row.legacy_session_ids for s in sessions())
    child = row.legacy_session_ids[0]
    assert client.post(f'/api/mobile/1/sessions/{child}/report', headers=PILGRIM,
                       json={'rpe': 0, 'pain': 0}).status_code == 200
    grouped = next(s for s in sessions() if s['ref']['source'] == 'journey')
    assert grouped['actions'] == []
    assert grouped['partial_legacy'][0]['report']['pain'] == 0
    assert 'report' in grouped['partial_legacy'][1]['actions']
    headers = {**PILGRIM, 'Idempotency-Key': 'safety-1'}
    body = {'pain': 4, 'session': grouped['ref']}
    result = client.post('/api/mobile/1/danger', headers=headers, json=body)
    assert result.status_code == 200, result.text
    result = result.json()
    assert result['suspended'] and result['alert']['state'] == 'open'
    assert client.post('/api/mobile/1/danger', headers=headers, json=body).json() == result
    assert client.post('/api/mobile/1/danger', headers=headers, json={**body, 'pain': 5}).status_code == 409
    assert db.scalar(select(JourneyReport).where(JourneyReport.session_id == row.id)) is None
    assert db.get(Session, row.legacy_session_ids[1]).status == 'stopped'
    assert db.get(Session, child).status == 'completed'
    staff = client.get('/api/platform/pilgrims/1', headers=auth(2)).json()
    assert next(s for s in staff['sessions'] if s['id'] == row.id)['status'] == 'interrupted'
    aid = result['alert']['id']
    post(client, f'/alerts/{aid}/actions', {'action': 'acknowledge', 'note': 'تمت متابعة التنبيه'}, 2)
    post(client, f'/alerts/{aid}/actions', {'action': 'resolve', 'note': 'تمت مراجعة الحالة'}, 2)
    snapshot = client.get(MOBILE + '/overview', headers=PILGRIM).json()
    assert snapshot['suspended'] and snapshot['alerts'][0]['acknowledged']


def test_schedule_zone_and_eligible_instant(env):
    client, db = env
    consent(client)
    row = grouped_session(client, db)
    row.schedule_timezone = 'Asia/Riyadh'
    row.scheduled_at = datetime(2030, 5, 1, 1, 0)
    person = db.get(Pilgrim, 1)
    assert calendar(db, row)[0].utcoffset() == timedelta(hours=3)
    before = datetime(2030, 4, 30, 21, 59, tzinfo=timezone.utc)
    assert available_actions(db, person, row, now=before) == []
    assert 'start' in available_actions(db, person, row, now=before + timedelta(minutes=1))
    assert 'start' not in available_actions(db, person, row, now=before + timedelta(days=2))


def test_concurrent_help_uses_one_committed_receipt(tmp_path):
    engine = create_engine('sqlite:///' + (tmp_path / 'receipts.db').as_posix())
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as db:
        db.add(Pilgrim(id=1, name='اختبار', age=60, city='فاس', consent=True))
    barrier = Barrier(2)
    def worker():
        with factory() as db:
            barrier.wait(timeout=15)
            return checkin(db=db, pid=1, p={'kind': 'pilgrim', 'sub': '1'}, key='device-operation-1',
                           body=CheckinIn(state='help'))
    with ThreadPoolExecutor(2) as workers:
        a, b = [task.result() for task in [workers.submit(worker), workers.submit(worker)]]
    assert a == b
    with factory() as db:
        assert db.scalar(select(func.count(Alert.id))) == db.scalar(select(func.count(DailyCheckin.id))) == 1
    engine.dispose()

