import pytest
from backend.rules.engine import evaluate
def report(rpe,pain=0): return {'rpe':rpe,'pain':pain}
def actions(ds): return {d['action'] for d in ds}
def test_progression_requires_two_painless_sessions():
    assert 'PROPOSE_INCREASE' not in actions(evaluate([report(4)]))
    d=evaluate([report(4),report(4)])
    assert d[0]['proposed_increase_percent']==10
    assert d[0]['validation_status']=='PENDING_MEDICAL_VALIDATION'
    assert 'PROPOSE_INCREASE' not in actions(evaluate([report(4,1),report(4)]))
@pytest.mark.parametrize('rpe',[5,6])
def test_maintenance_boundaries(rpe): assert 'MAINTAIN' in actions(evaluate([report(rpe)]))
def test_reduction_needs_two_sessions_and_has_no_invented_amount():
    assert not evaluate([report(7)])
    assert 'REVIEW_REDUCTION' in actions(evaluate([report(7),report(7)]))
@pytest.mark.parametrize('pain',[4,5,10])
def test_pain_overrides_progression(pain):
    ds=evaluate([report(3),report(3,pain)])
    assert actions(ds)=={'SUSPEND'}
def test_below_pain_boundary(): assert 'SUSPEND' not in actions(evaluate([report(4,3)]))
@pytest.mark.parametrize('danger',['chest_pain','dizziness','fainting','unusual_breathlessness','acute_joint_pain'])
def test_each_danger_stops_even_with_zero_pain(danger):
    assert actions(evaluate([report(0),report(0)],danger_signs=[danger]))=={'SUSPEND'}
@pytest.mark.parametrize('days,action',[(1,None),(2,'REMINDER'),(3,'HUMAN_CONTACT'),(4,'HUMAN_CONTACT')])
def test_inactivity(days,action):
    assert actions(evaluate(inactive_days=days))==({action} if action else set())
@pytest.mark.parametrize('t0,t1,goal,action',[(300,400,400,'PROPOSE_COMPLETION'),(300,350,400,'REVIEW_NEW_CYCLE'),(400,400,400,'REVIEW_NEW_CYCLE'),(300,400,None,'MISSING_GOAL')])
def test_preparation(t0,t1,goal,action): assert action in actions(evaluate(t0=t0,t1=t1,goal=goal))
