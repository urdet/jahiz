import os
os.environ['DEMO_MODE']='true'
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine,select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from backend.main import app
from backend.core.database import Base,get_db
from backend.models import Alert,AuditLog,Pilgrim,Session,User
from backend.core.security import token
from backend.seed import seed,DEMO_PASSWORD
@pytest.fixture
def env():
    engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(engine); db=sessionmaker(bind=engine,expire_on_commit=False)(); seed(db)
    def dependency(): yield db
    app.dependency_overrides[get_db]=dependency
    with TestClient(app) as client: yield client,db
    app.dependency_overrides.clear(); db.close(); engine.dispose()
def auth(uid=2,kind='staff'): return {'Authorization':'Bearer '+token(uid,kind)}
def test_complete_mobile_alert_intervention_path(env):
    c,db=env
    login=c.post('/api/demo/mobile-login',json={'email':'encadrant@jahiz.example','password':DEMO_PASSWORD})
    assert login.status_code==200
    headers={'Authorization':'Bearer '+login.json()['access_token']}
    assert c.post('/api/mobile/1/consent',headers=headers).status_code==200
    sid=c.get('/api/mobile/1',headers=headers).json()['sessions'][0]['id']
    response=c.post(f'/api/mobile/1/sessions/{sid}/report',headers=headers,json={'rpe':6,'pain':4,'elapsed_seconds':20})
    assert response.status_code==200 and response.json()['suspended']
    alert=next(a for a in c.get('/api/alerts',headers=auth()).json() if a['pilgrim_id']==1)
    assert alert['rule']=='R4' and alert['ai']['safety_override']
    intervention=c.post(f"/api/alerts/{alert['id']}/interventions",headers=auth(),json={'note':'Contact effectué, orientation vers le référent.','outcome':'referred'})
    assert intervention.status_code==200
    assert db.get(Pilgrim,1).suspended # Alert closure never resumes exercise.
    assert c.post(f'/api/mobile/1/sessions/{sid}/report',headers=headers,json={'rpe':0,'pain':0}).status_code==409
    assert db.scalar(select(AuditLog).where(AuditLog.action=='INTERVENTION_RECORDED'))
def test_strict_rbac_and_mobile_scope(env):
    c,_=env
    assert c.get('/api/pilgrims/11',headers=auth()).status_code==404
    assert c.get('/api/pilgrims/1',headers=auth(3)).status_code==404
    assert c.get('/api/users',headers=auth()).status_code==403
    assert c.get('/api/mobile/2',headers=auth(1,'pilgrim')).status_code==403
    assert c.get('/api/pilgrims',headers=auth(1,'pilgrim')).status_code==403
    assert c.get('/api/pilgrims').status_code==401
def test_invalid_report_and_consent(env):
    c,_=env
    sid=c.get('/api/mobile/1',headers=auth(1,'pilgrim')).json()['sessions'][0]['id']
    assert c.post(f'/api/mobile/1/sessions/{sid}/report',headers=auth(1,'pilgrim'),json={'rpe':3,'pain':4}).status_code==409
    for bad in [{'rpe':11,'pain':4},{'rpe':2,'pain':-1},{'rpe':3,'pain':0,'danger_signs':['unknown']},{'rpe':True,'pain':0}]:
        assert c.post(f'/api/mobile/1/sessions/{sid}/report',headers=auth(1,'pilgrim'),json=bad).status_code==422
def test_admin_cannot_approve_clinical_decision(env):
    c,db=env
    a=Alert(pilgrim_id=1,rule='R1',action='PROPOSE_INCREASE',priority='low',reason='Proposition test',ai={}); db.add(a); db.commit()
    assert c.post(f'/api/alerts/{a.id}/interventions',headers=auth(1),json={'note':'Validation test','outcome':'approve'}).status_code==403
def test_inactivity_idempotency(env):
    c,_=env
    c.post('/api/follow-up/inactivity',headers=auth()); n=len(c.get('/api/alerts',headers=auth()).json())
    c.post('/api/follow-up/inactivity',headers=auth()); assert len(c.get('/api/alerts',headers=auth()).json())==n
def test_deactivated_user_token_is_rejected(env):
    c,_=env
    assert c.patch('/api/users/2/active',headers=auth(1)).status_code==200
    assert c.get('/api/pilgrims',headers=auth()).status_code==401
def test_danger_suspends_without_fabricating_rpe_or_pain(env):
    c,db=env
    c.post('/api/mobile/1/consent',headers=auth(1,'pilgrim'))
    result=c.post('/api/mobile/1/danger',headers=auth(1,'pilgrim'),json={'signs':['chest_pain']})
    assert result.status_code==200 and result.json()['suspended']
    assert db.get(Pilgrim,1).suspended
    assert result.json()['decisions'][0]['rule']=='STOP'
def test_duplicate_assessment_is_conflict_not_server_error(env):
    c,_=env
    assert c.post('/api/pilgrims/1/assessments',headers=auth(),json={'phase':'T0','walk_m':300}).status_code==409
def test_rule_draft_never_activates_and_requires_admin(env):
    c,_=env
    body={'version':'1.0.1','reference_note':'Revue du référentiel en attente.','parameters':{'R4.nrs_min':5}}
    assert c.post('/api/rule-configurations',headers=auth(),json=body).status_code==403
    result=c.post('/api/rule-configurations',headers=auth(1),json=body)
    assert result.status_code==200
    assert result.json()['payload']['activation']=='DRAFT_NOT_ACTIVE'
    active=c.get('/api/rules',headers=auth()).json()
    assert next(r for r in active['rules'] if r['id']=='R4')['nrs_min']==4
