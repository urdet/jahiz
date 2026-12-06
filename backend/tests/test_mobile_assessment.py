from sqlalchemy import select
from backend.models import Assessment, Pilgrim, RuleExecution
from backend.tests.test_workflow import env, auth


def test_mobile_draft_requires_consent_and_scope_and_never_approves(env):
    client, db = env
    mobile = auth(1, 'pilgrim')
    endpoint = '/api/mobile/1/assessment-draft'
    body = {'chair_reps': 8, 'walk_m': 280, 'standing_seconds': 9, 'grip_kg': 18, 'tug_seconds': 13}
    assert client.post(endpoint, headers=mobile, json=body).status_code == 409
    assert client.post('/api/mobile/1/consent', headers=mobile).status_code == 200
    before = len(list(db.scalars(select(Assessment))))
    executions = len(list(db.scalars(select(RuleExecution))))
    assert client.post(endpoint, headers=auth(), json=body).status_code == 403
    assert client.post(endpoint, headers=auth(2, 'pilgrim'), json=body).status_code == 403
    result = client.post(endpoint, headers=mobile, json=body)
    assert result.status_code == 200, result.text
    assert result.json()['status'] == 'PENDING_REVIEW'
    assert db.get(Pilgrim, 1).intake['assessment_draft']['results'] == body
    assert len(list(db.scalars(select(Assessment)))) == before
    assert len(list(db.scalars(select(RuleExecution)))) == executions
    assert client.post(endpoint, headers=mobile, json={}).status_code == 422
    assert client.post(endpoint, headers=mobile, json={'grip_kg': -1}).status_code == 422
    assert client.post(endpoint, headers=mobile, json={'status': 'APPROVED', **body}).status_code == 422
