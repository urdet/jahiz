"""End-to-end platform workflows against disposable synthetic databases only."""
import copy
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import os
from pathlib import Path
import subprocess
import sys
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker
from backend.tests.test_workflow import env, auth
from backend.models import (Base, User, Pilgrim, SupervisorAssignment, WaitingEntry,
    LibraryVersion, IndividualProgram, NotificationDelivery, Session, SessionReport)
from backend.services.allocation import allocate


def post(c, path, data, uid=1):
    response = c.post('/api/platform' + path, headers=auth(uid), json=data)
    assert response.status_code == 200, response.text
    return response.json()


def exercise(c):
    item = post(c, '/library/exercises', {'name': 'تمرين توازن', 'definition': {
        'instructions': 'تعليمات مراجعة من المختص', 'safety_instructions': 'توقف عند الإبلاغ عن خطر',
        'measurements': [{'key': 'count', 'label': 'التكرار', 'type': 'repetitions', 'unit': 'rep', 'required': True}],
        'media': [{'type': 'image', 'url': 'https://example.test/exercise.png'}]}})
    assert c.post(f"/api/platform/library/exercises/{item['id']}/approve", headers=auth(1), json={'note': 'محاولة اعتماد إداري'}).status_code == 403
    approved = post(c, f"/library/exercises/{item['id']}/approve", {'note': 'مراجعة مهنية للمحتوى المحدد'}, 2)
    return approved


def definition(vid):
    return {'days': [{'day': n, 'sessions': ([{'key': 'morning', 'name': 'حصة تحضير', 'time': '00:00',
             'exercises': [{'exercise_version_id': vid, 'parameters': {'count': 5}, 'rest_seconds': 30}]}] if n == 1 else [])} for n in range(1, 15)]}


def consent(c, pid=1):
    assert c.post(f'/api/mobile/{pid}/consent', headers=auth(pid, 'pilgrim')).status_code == 200


def test_library_immutable_versions_permissions_and_validation(env):
    c, db = env
    ex = exercise(c)
    original = db.get(LibraryVersion, ex['current_version_id'])
    saved = copy.deepcopy(original.definition)
    updated = c.patch(f"/api/platform/library/exercises/{ex['id']}", headers=auth(1),
                      json={'revision': ex['revision'], 'definition': {**ex['definition'], 'instructions': 'نسخة جديدة'}})
    assert updated.status_code == 200, updated.text
    assert updated.json()['validation_status'] == 'pending'
    assert db.get(LibraryVersion, original.id).definition == saved
    assert c.patch(f"/api/platform/library/exercises/{ex['id']}", headers=auth(1), json={'revision': ex['revision'], 'name': 'قديم'}).status_code == 409
    assert c.post('/api/platform/library/exercises', headers=auth(2), json={'name': 'تمرين', 'definition': {}}).status_code == 403
    assert c.post('/api/platform/library/exercises', headers=auth(1), json={'name': 'تمرين', 'definition': {'media': [{'type': 'image', 'url': 'javascript:alert(1)'}]}}).status_code == 422
    assert c.post('/api/platform/library/templates', headers=auth(1), json={'name': 'ناقص', 'definition': {'days': []}}).status_code == 422
    duplicated = post(c, f"/library/exercises/{ex['id']}/duplicate", {'name': 'نسخة مستقلة'})
    assert duplicated['id'] != ex['id'] and duplicated['validation_status'] == 'pending'


def test_questionnaires_snapshot_validation_and_intake_draft_preservation(env):
    c, db = env
    consent(c)
    form = post(c, '/library/questionnaires', {'name': 'استبيان السفر', 'definition': {'questions': [
        {'key': 'travel', 'label': 'موعد السفر', 'type': 'date', 'required': True},
        {'key': 'support', 'label': 'مرافق', 'type': 'boolean', 'required': True},
        {'key': 'distance', 'label': 'المسافة', 'type': 'number', 'min': 0, 'max': 100},
        {'key': 'choices', 'label': 'اختيار', 'type': 'multiple_choice', 'options': ['أ', 'ب']}]}})
    path = '/pilgrims/1/questionnaire-responses'
    assert c.post('/api/platform' + path, headers=auth(2), json={'questionnaire_version_id': form['current_version_id'], 'answers': {'support': False}}).status_code == 422
    response = post(c, path, {'questionnaire_version_id': form['current_version_id'], 'answers': {'travel': '2027-05-01', 'support': False, 'distance': 0, 'choices': ['أ']}}, 2)
    assert response['answers']['support'] is False and response['answers']['distance'] == 0
    assert c.patch('/api/platform/library/questionnaires/' + str(form['id']), headers=auth(1), json={'revision': 1, 'definition': {**form['definition'], 'active': False}}).status_code == 200
    assert post(c, '/library/questionnaires', {'name': 'استبيان آخر', 'definition': {'questions': [{'key': 'note', 'label': 'ملاحظة', 'type': 'text'}]}})['id']
    detail = c.get('/api/platform/pilgrims/1', headers=auth(2)).json()
    assert detail['questionnaire_responses'][0]['definition_snapshot']['active'] is True
    assert detail['questionnaire_responses'][0]['version'] == 1
    assert detail['questionnaire_responses'][0]['questionnaire_name'] == 'استبيان السفر'
    assert c.post('/api/platform' + path, headers=auth(2), json={'questionnaire_version_id': form['current_version_id'], 'answers': response['answers']}).status_code == 409
    assert c.post('/api/mobile/1/assessment-draft', headers=auth(1, 'pilgrim'), json={'walk_m': 200}).status_code == 200
    assert c.patch('/api/pilgrims/1/intake', headers=auth(2), json={'objectives': 'هدف', 'mobility': 'مشية', 'health_declarations': '', 'source_note': 'تصريح المشارك'}).status_code == 200
    assert 'assessment_draft' in c.get('/api/pilgrims/1', headers=auth(2)).json()['intake']


def test_assessment_cycles_comparison_and_approved_category_rules(env):
    c, db = env
    consent(c)
    ex = exercise(c)
    item = {'key': 'balance', 'exercise_version_id': ex['current_version_id'], 'measurements': [
        {'key': 'count', 'label': 'تكرار', 'type': 'repetitions', 'unit': 'rep', 'required': True}]}
    definitions = {}
    for phase in ('initial', 'final'):
        a = post(c, '/library/assessments', {'name': 'تقييم ' + phase, 'definition': {'phase': phase, 'items': [item]}})
        definitions[phase] = post(c, f"/library/assessments/{a['id']}/approve", {'note': 'مراجعة القياسات والتعليمات'}, 2)
    for phase, value in [('initial', 5), ('final', 8)]:
        denied = {'assessment_version_id': definitions[phase]['current_version_id'], 'phase': phase, 'cycle': 1, 'results': {'balance': {'count': value}}}
        assert c.post('/api/platform/pilgrims/1/assessments', headers=auth(1), json=denied).status_code == 403
        assert c.post('/api/platform/pilgrims/1/assessments', headers=auth(3), json=denied).status_code == 403
        post(c, '/pilgrims/1/assessments', {'assessment_version_id': definitions[phase]['current_version_id'], 'phase': phase, 'cycle': 1, 'results': {'balance': {'count': value}}}, 2)
    comparison = c.get('/api/platform/pilgrims/1/comparison', headers=auth(2)).json()
    assert comparison['comparable'][0]['change'] == 3 and comparison['incompatible'] == []
    assert c.post('/api/platform/pilgrims/1/assessments', headers=auth(2), json={'assessment_version_id': definitions['initial']['current_version_id'], 'phase': 'initial', 'results': {'balance': {'count': 4}}}).status_code == 409
    post(c, '/pilgrims/1/assessments', {'assessment_version_id': definitions['initial']['current_version_id'], 'phase': 'initial', 'cycle': 2, 'results': {'balance': {'count': 6}}}, 2)
    category = post(c, '/library/categories', {'name': 'تصنيف مهني', 'definition': {'description': 'مثال اختبار فقط', 'criteria': [
        {'source': 'assessment', 'key': 'balance.count', 'op': 'gte', 'value': 6, 'explanation': 'قاعدة اختبار مقدمة للمراجعة المهنية'}]}})
    suggestion = c.get('/api/platform/pilgrims/1/category-suggestions', headers=auth(2)).json()['items'][0]
    assert not suggestion['approved'] and not suggestion['matched']
    category = post(c, f"/library/categories/{category['id']}/approve", {'note': 'اعتماد قاعدة اختبار في قاعدة معزولة'}, 2)
    suggestion = c.get('/api/platform/pilgrims/1/category-suggestions', headers=auth(2)).json()['items'][0]
    assert suggestion['approved'] and suggestion['matched']
    selected = post(c, '/pilgrims/1/category', {'category_id': category['id'], 'note': 'قرار المشرف مع المشارك'}, 2)
    assert selected['category_version_id'] == category['current_version_id']
    assert c.get('/api/platform/pilgrims/11/comparison', headers=auth(2)).status_code == 404


def test_activation_resolves_only_matching_approved_exercise_snapshot(env):
    c, _ = env
    consent(c)
    item = post(c, '/library/exercises', {'name': 'تمرين محفوظ في المسودة',
        'definition': {'instructions': 'التعليمات الأصلية',
            'measurements': [{'key': 'count', 'label': 'التكرار', 'type': 'repetitions'}]}})
    programme = post(c, '/pilgrims/1/programs', {'name': 'مسودة برنامج',
        'definition': definition(item['current_version_id']),
        'start_date': date.today().isoformat()}, 2)
    edit_url = f"/api/platform/library/exercises/{item['id']}"
    edited = c.patch(edit_url, headers=auth(1), json={'revision': item['revision'],
        'definition': {**item['definition'], 'instructions': 'تعليمات مختلفة'}})
    assert edited.status_code == 200, edited.text
    other = post(c, f"/library/exercises/{item['id']}/approve", {'note': 'مراجعة الإصدار المختلف'}, 2)
    endpoint = f"/api/platform/programs/{programme['id']}/activate"
    blocked = c.post(endpoint, headers=auth(2), json={})
    assert blocked.status_code == 409
    assert 'تمرين محفوظ في المسودة' in blocked.json()['detail']
    unchanged = c.get(f"/api/platform/programs/{programme['id']}", headers=auth(2)).json()
    assert unchanged['definition'] == programme['definition']
    restored = c.patch(edit_url, headers=auth(1), json={'revision': other['revision'],
        'definition': item['definition']})
    assert restored.status_code == 200, restored.text
    approved = post(c, f"/library/exercises/{item['id']}/approve", {'note': 'مراجعة الإصدار المطابق'}, 2)
    active = c.post(endpoint, headers=auth(2), json={})
    assert active.status_code == 200, active.text
    entry = active.json()['definition']['days'][0]['sessions'][0]['exercises'][0]
    assert entry['exercise_version_id'] == approved['current_version_id']
    session = c.get('/api/platform/sessions?pilgrim_id=1', headers=auth(2)).json()['items'][0]
    assert session['prescription'][0]['exercise_version_id'] == approved['current_version_id']


def test_personal_program_session_alert_message_notification_workflow(env):
    c, db = env
    consent(c)
    ex = exercise(c)
    template = post(c, '/library/templates', {'name': 'قالب أسبوعين', 'definition': definition(ex['current_version_id'])})
    personal = post(c, '/pilgrims/1/programs', {'name': 'تحضير شخصي', 'template_version_id': template['current_version_id'], 'start_date': date.today().isoformat()}, 2)
    changed = copy.deepcopy(personal['definition'])
    changed['days'][0]['sessions'][0]['exercises'][0]['parameters']['count'] = 7
    update = c.patch('/api/platform/programs/' + str(personal['id']), headers=auth(2), json={'revision': 1, 'definition': changed})
    assert update.status_code == 200, update.text
    assert db.get(LibraryVersion, template['current_version_id']).definition['days'][0]['sessions'][0]['exercises'][0]['parameters']['count'] == 5
    assert c.post(f"/api/platform/programs/{personal['id']}/activate", headers=auth(1)).status_code == 403
    assert c.post(f"/api/platform/programs/{personal['id']}/activate", headers=auth(3)).status_code == 403
    active = post(c, f"/programs/{personal['id']}/activate", {}, 2)
    assert active['status'] == 'active'
    assert c.post(f"/api/platform/programs/{personal['id']}/activate", headers=auth(2)).status_code == 409
    session = c.get('/api/platform/sessions?pilgrim_id=1', headers=auth(2)).json()['items'][0]
    assert session['prescription'][0]['parameters']['count'] == 7
    post(c, f"/sessions/{session['id']}/events", {'type': 'rest', 'seconds': 45}, 2)
    post(c, f"/sessions/{session['id']}/events", {'type': 'resume'}, 2)
    report = post(c, f"/sessions/{session['id']}/report", {'condition': 'bad', 'rpe': 5, 'pain': 0, 'elapsed_seconds': 60, 'interrupted': True, 'interruption_reason': 'طلب توقف', 'measurements': {'0': {'count': 7}}}, 2)
    assert report['report']['pain'] == 0 and not report['suspended']
    assert c.post(f"/api/platform/sessions/{session['id']}/report", headers=auth(2), json={'condition': 'good', 'rpe': 0, 'pain': 0}).status_code == 409
    alert = next(a for a in c.get('/api/platform/alerts', headers=auth(2)).json()['items'] if a['session_id'] == session['id'])
    for action, expected in [('acknowledge', 'acknowledged'), ('escalate', 'escalated'), ('resolve', 'resolved')]:
        response = post(c, f"/alerts/{alert['id']}/actions", {'action': action, 'note': 'متابعة مهنية موثقة'}, 2)
        assert response['lifecycle_status'] == expected
    message = post(c, '/messages', {'pilgrim_id': 1, 'body': 'كيف كانت الحصة؟'}, 2)
    mobile = c.get('/api/platform/mobile/1/messages', headers=auth(1, 'pilgrim')).json()['items']
    assert mobile[-1]['id'] == message['id']
    assert c.get('/api/platform/mobile/1/messages', headers=auth(2, 'pilgrim')).status_code == 403
    assert c.post('/api/platform/mobile/1/messages', headers=auth(1, 'pilgrim'), json={'body': 'شكراً، أحتاج متابعة'}).status_code == 200
    assert c.get('/api/platform/notifications', headers=auth(2)).json()['unread'] > 0
    assert c.get('/api/platform/mobile/1/notifications', headers=auth(1, 'pilgrim')).json()['unread'] > 0
    # Published sessions remain consumable through the unchanged legacy mobile endpoint.
    old = c.get('/api/mobile/1', headers=auth(1, 'pilgrim')).json()
    assert any(s['id'] in session['legacy_session_ids'] for s in old['sessions'])


def test_delivery_boundary_settings_and_permission_enforcement(env):
    c, db = env
    assert c.patch('/api/platform/settings', headers=auth(2), json={'settings': {'locale': 'ar'}}).status_code == 403
    assert c.patch('/api/platform/settings', headers=auth(1), json={'settings': {'capacity': 500}}).status_code == 422
    assert c.patch('/api/platform/settings', headers=auth(1), json={'settings': {'notification_channels': ['in_app', 'push']}}).status_code == 200
    post(c, '/messages', {'pilgrim_id': 1, 'body': 'رسالة داخل التطبيق'}, 2)
    deliveries = c.get('/api/platform/delivery-status', headers=auth(1)).json()
    assert deliveries['external'] == 'unavailable'
    assert any(d['channel'] == 'push' and d['status'] == 'blocked' and 'credentials' in d['error'] for d in deliveries['items'])
    assert c.get('/api/platform/settings', headers=auth(1, 'pilgrim')).status_code == 403
    assert c.post('/api/platform/messages', headers=auth(2), json={'pilgrim_id': 11, 'body': 'خارج النطاق'}).status_code == 404


def test_legacy_report_finishes_a_resting_journey_session(env):
    c, db = env
    consent(c)
    ex = exercise(c)
    personal = post(c, '/pilgrims/1/programs', {'name': 'توافق الهاتف',
        'definition': definition(ex['current_version_id']), 'start_date': date.today().isoformat()}, 2)
    post(c, f"/programs/{personal['id']}/activate", {}, 2)
    session = c.get('/api/platform/sessions?pilgrim_id=1', headers=auth(2)).json()['items'][0]
    post(c, f"/sessions/{session['id']}/events", {'type': 'rest', 'seconds': 20}, 2)
    legacy = c.post(f"/api/mobile/1/sessions/{session['legacy_session_ids'][0]}/report",
        headers=auth(1, 'pilgrim'), json={'rpe': 5, 'pain': 0, 'elapsed_seconds': 60})
    assert legacy.status_code == 200, legacy.text
    updated = c.get('/api/platform/sessions?pilgrim_id=1', headers=auth(2)).json()['items'][0]
    assert updated['status'] == 'completed'
    assert updated['report'] is None  # No condition or measurements fabricated from old reports.


def test_capacity_hard_limit_waiting_fifo_and_deactivation(env):
    c, db = env
    # Fill each direct supervisor to 49, preserving all synthetic existing people.
    for uid in (2, 3):
        count = db.scalar(select(func.count(SupervisorAssignment.id)).where(SupervisorAssignment.supervisor_id == uid))
        for i in range(49 - count):
            p = Pilgrim(name=f'حاج اختبار {uid}-{i}', age=65, city='الرباط', consent=True)
            db.add(p); db.flush()
            db.add(SupervisorAssignment(pilgrim_id=p.id, supervisor_id=uid))
    db.commit()
    first = post(c, '/pilgrims', {'name': 'منتظر أول', 'age': 65, 'city': 'الرباط'})
    second = post(c, '/pilgrims', {'name': 'منتظر ثان', 'age': 65, 'city': 'الرباط'})
    assert first['allocation']['status'] == second['allocation']['status'] == 'waiting'
    assert c.post('/api/pilgrims/1/assignment', headers=auth(1), json={'supervisor_id': 3}).status_code == 409
    replacement = post(c, '/supervisors', {'name': 'مشرف جديد', 'email': 'new@example.test', 'password': 'Secure-Example-2026!'})
    assert replacement['assigned'] == 2
    assert db.scalar(select(SupervisorAssignment.supervisor_id).where(SupervisorAssignment.pilgrim_id == first['id'])) == replacement['id']
    assert c.get('/api/platform/waiting', headers=auth(1)).json()['total'] == 0
    assert c.patch('/api/platform/supervisors/2', headers=auth(1), json={'active': False}).status_code == 200
    capacities = c.get('/api/platform/supervisors', headers=auth(1)).json()['items']
    assert all(s['assigned'] <= 49 for s in capacities)
    assert next(s for s in capacities if s['id'] == 2)['assigned'] == 0
    assert c.get('/api/platform/waiting', headers=auth(1)).json()['total'] == 2


def test_independent_transactions_never_overbook_last_slot(tmp_path):
    engine = create_engine('sqlite:///' + (tmp_path / 'allocation.db').as_posix(), connect_args={'check_same_thread': False, 'timeout': 15})
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as db:
        db.add(User(id=1, email='s@example.test', name='مشرف', password_hash='unused', role='ENCADRANT', active=True, clinical_authority=False))
        for n in range(1, 51): db.add(Pilgrim(id=n, name=f'حاج {n}', age=65, city='الرباط', consent=True))
        db.flush()
        for n in range(1, 49): db.add(SupervisorAssignment(pilgrim_id=n, supervisor_id=1))
        db.commit()
    def claim(pid):
        with factory() as db:
            result = allocate(db, pid)
            db.commit()
            return result['status']
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(claim, [49, 50]))
    assert sorted(results) == ['assigned', 'waiting']
    with factory() as db:
        assert db.scalar(select(func.count(SupervisorAssignment.id))) == 49
        assert db.scalar(select(func.count(WaitingEntry.id))) == 1
    engine.dispose()


def test_migration_roundtrip_metadata_and_legacy_data(tmp_path):
    # Fresh process isolates environment-owned engine from fixture/import state.
    database = tmp_path / 'migration.db'
    script = """
from alembic.config import Config
from alembic import command
from alembic.migration import MigrationContext
from alembic.autogenerate import compare_metadata
from sqlalchemy import text
from backend.core.database import engine,Base
import backend.models
c=Config('backend/alembic.ini')
command.upgrade(c,'0003')
with engine.begin() as db:
 db.execute(text(\"INSERT INTO users(id,email,name,password_hash,role,active,clinical_authority) VALUES(1,'kept@test.test','Keep','hash','ADMIN',1,0)\"))
command.upgrade(c,'head')
with engine.connect() as db:
 assert compare_metadata(MigrationContext.configure(db),Base.metadata)==[]
 assert db.execute(text('select count(*) from users')).scalar()==1
command.downgrade(c,'0003')
with engine.connect() as db: assert db.execute(text('select count(*) from users')).scalar()==1
command.upgrade(c,'head')
with engine.connect() as db: assert compare_metadata(MigrationContext.configure(db),Base.metadata)==[]
engine.dispose()
"""
    result = subprocess.run([sys.executable, '-B', '-c', script], env={**os.environ, 'DATABASE_URL': 'sqlite:///' + database.as_posix()}, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
