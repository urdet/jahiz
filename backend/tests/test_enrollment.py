from datetime import timedelta
from sqlalchemy import select
from backend.models import Exercise,Session,utcnow
from backend.tests.test_workflow import env,auth

def registration():
    return dict(email='pilgrim@example.test',password='Secure-Example-2026!',name='حاج تجريبي',age=65,city='الرباط',consent=True,intake=dict(objectives='الاستعداد للحج',mobility='أمشي باستقلالية',health_declarations='لا يوجد',source_note='تصريح عند التسجيل'))

def test_registration_and_shared_supervision(env):
    c,db=env
    response=c.post('/api/enrollment/register',json=registration())
    assert response.status_code==200,response.text
    data=response.json();pid=data['pilgrim_id'];mobile={'Authorization':'Bearer '+data['access_token']}
    assert c.get(f'/api/mobile/{pid}',headers=mobile).json()['cohort'] is None
    assert c.get('/api/pilgrims',headers=mobile).status_code==403
    assert c.get(f'/api/pilgrims/{pid}',headers=auth()).status_code==404
    assert c.post('/api/enrollment/register',json=registration()).status_code==409
    assert c.post('/api/enrollment/login',json={'email':registration()['email'],'password':registration()['password']}).status_code==200
    ex=db.scalar(select(Exercise));ex.status='VALIDATED';db.commit()
    body=dict(name='فئة التحضير',description='برنامج بإشراف مشترك',weeks=4,supervisor_ids=[2,3],schedule=[dict(exercise_id=ex.id,scheduled_at=(utcnow()+timedelta(days=1)).isoformat(),target_seconds=90,instructions='تعليمات المختص')])
    assert c.post('/api/cohorts',headers=auth(),json=body).status_code==403
    response=c.post('/api/cohorts',headers=auth(1),json=body)
    assert response.status_code==200,response.text
    cid=response.json()['id']
    assert c.post(f'/api/cohorts/{cid}/members',headers=auth(1),json={'pilgrim_id':pid}).status_code==200
    for uid in (2,3): assert c.get(f'/api/pilgrims/{pid}',headers=auth(uid)).status_code==200
    assert len(c.get(f'/api/mobile/{pid}',headers=mobile).json()['cohort']['supervisors'])==2
    assert c.post(f'/api/cohorts/{cid}/publish',headers=auth(3)).status_code==403
    assert c.post(f'/api/cohorts/{cid}/publish',headers=auth()).status_code==200
    sessions=c.get(f'/api/mobile/{pid}',headers=mobile).json()['sessions']
    assert len(sessions)==1 and sessions[0]['target_seconds']==90
    assert c.post(f'/api/cohorts/{cid}/publish',headers=auth()).status_code==409
    # Registration now auto-assigns a responsible supervisor. Move that direct
    # responsibility to 2 so removing co-supervisor 3 tests cohort-only access.
    assert c.post(f'/api/pilgrims/{pid}/assignment',headers=auth(1),json={'supervisor_id':2}).status_code==200
    # Removing a co-supervisor revokes their group-derived profile access.
    body.update(supervisor_ids=[2],revision=1)
    assert c.patch(f'/api/cohorts/{cid}',headers=auth(3),json=body).status_code==403
    assert c.patch(f'/api/cohorts/{cid}',headers=auth(1),json=body).status_code==200
    assert c.get(f'/api/pilgrims/{pid}',headers=auth(3)).status_code==404

def test_registration_requires_consent_and_complete_intake(env):
    c,_=env;body=registration();body['consent']=False
    assert c.post('/api/enrollment/register',json=body).status_code==422
    body=registration();body['intake']['mobility']=' '
    assert c.post('/api/enrollment/register',json=body).status_code==422

def test_cohort_publish_is_atomic(env):
    c,db=env
    ex=db.scalar(select(Exercise))
    body=dict(name='فئة تجريبية',description='اختبار النشر الآمن',weeks=2,supervisor_ids=[2],schedule=[dict(exercise_id=ex.id,scheduled_at=(utcnow()+timedelta(days=1)).isoformat(),target_seconds=60,instructions='تعليمات')])
    cid=c.post('/api/cohorts',headers=auth(1),json=body).json()['id']
    from backend.models import Pilgrim,CohortMember
    p=db.get(Pilgrim,1);p.consent=True
    db.add(CohortMember(cohort_id=cid,pilgrim_id=1));db.commit()
    before=len(list(db.scalars(select(Session))))
    assert c.post(f'/api/cohorts/{cid}/publish',headers=auth()).status_code==409
    assert len(list(db.scalars(select(Session))))==before
