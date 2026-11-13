from backend.ai.prioritizer import train,prioritize
def test_reproducible_metrics_and_safety_override():
    model=train()
    assert model['test_samples']==300
    assert model['metrics']['critical_cases']>0
    assert model['metrics']['hybrid_critical_sensitivity']==1
    result=prioritize(pain=0,rpe=0,safety=True)
    assert result['safety_override'] is True
    assert 0<=result['score']<=1
