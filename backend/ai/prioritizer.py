"""Small reproducible learned logistic model; synthetic benchmark, no clinical validity."""
import json,math,random
from pathlib import Path
MODEL_PATH=Path(__file__).with_name('model.json')
FEATURES=['douleur déclarée','effort déclaré','inactivité','signe de danger']
def sigmoid(x): return 1/(1+math.exp(-max(-40,min(40,x))))
def features(pain=0,rpe=0,inactive_days=0,danger=False):
    return [pain/10,rpe/10,min(inactive_days,7)/7,int(danger)]
def train():
    rng=random.Random(20261113)
    data=[]
    for _ in range(1200):
        pain,rpe,days,danger=rng.randrange(11),rng.randrange(11),rng.randrange(8),rng.random()<.12
        # Synthetic labels deliberately reflect supplied safety criteria, not expert annotations.
        label=int(danger or pain>=4 or (rpe>=7 and days>=3))
        data.append((features(pain,rpe,days,danger),label,int(danger or pain>=4)))
    train_set,test_set=data[:900],data[900:]
    weights=[0.0]*4; bias=0.0
    for _ in range(400):
        grad=[0.0]*4; gb=0.0
        for x,y,_ in train_set:
            error=sigmoid(bias+sum(w*v for w,v in zip(weights,x)))-y
            gb+=error
            for j in range(4): grad[j]+=error*x[j]
        bias-=.8*gb/len(train_set)
        weights=[w-.8*g/len(train_set) for w,g in zip(weights,grad)]
    threshold=.5
    tp=fn=correct=hybrid_tp=critical_count=0
    for x,y,critical in test_set:
        pred=int(sigmoid(bias+sum(w*v for w,v in zip(weights,x)))>=threshold)
        correct+=pred==y
        if critical:
            critical_count+=1; tp+=pred; fn+=1-pred; hybrid_tp+=int(bool(pred or critical))
    return {'version':'synthetic-logistic-1','weights':weights,'bias':bias,'threshold':threshold,
            'seed':20261113,'training_samples':900,'test_samples':300,
            'metrics':{'critical_cases':critical_count,'model_critical_sensitivity':tp/(tp+fn),
                       'hybrid_critical_sensitivity':hybrid_tp/critical_count,'accuracy':correct/300},
            'limitations':'Étiquettes synthétiques dérivées des règles. Aucune validation clinique, aucune performance réelle inférée.'}
def load_model():
    return json.loads(MODEL_PATH.read_text()) if MODEL_PATH.exists() else train()
MODEL=load_model()
def prioritize(*,pain=0,rpe=0,inactive_days=0,danger=False,safety=False):
    x=features(pain,rpe,inactive_days,danger)
    contributions=[w*v for w,v in zip(MODEL['weights'],x)]
    probability=sigmoid(MODEL['bias']+sum(contributions))
    reasons=[{'feature':FEATURES[i],'contribution':round(c,3)} for i,c in sorted(enumerate(contributions),key=lambda z:-z[1]) if c>0]
    return {'model':MODEL['version'],'score':round(probability,4),'safety_override':bool(safety or danger),
            'reasons':reasons,'use':'Tri des dossiers synthétiques uniquement ; aucun diagnostic.'}
if __name__=='__main__':
    model=train(); MODEL_PATH.write_text(json.dumps(model,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(model['metrics'],indent=2))
