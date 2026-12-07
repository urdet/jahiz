"""Pure deterministic engine. Safety precedes proposals. Never changes load."""
import json
from pathlib import Path
CONFIG = json.loads((Path(__file__).resolve().parents[2] / 'shared/rules/v1.json').read_text(encoding='utf-8'))

def evaluate(reports=(), *, danger_signs=(), observed_pain=None, inactive_days=0, t0=None, t1=None, goal=None, config=None):
    cfg = config or CONFIG
    rules = {r['id']: r for r in cfg['rules']}
    decisions = []
    def add(rule, action, priority, reason, **extra):
        decisions.append(dict(rule=rule, action=action, priority=priority, reason=reason, version=cfg['version'], validation_status=cfg['status'], **extra))
    if danger_signs:
        add('STOP','SUSPEND','critical','Signe de danger déclaré : arrêt immédiat et contact humain.',signs=list(danger_signs))
    pain = observed_pain if observed_pain is not None else reports[-1]['pain'] if reports else None
    if pain is not None and pain >= rules['R4']['nrs_min']:
        add('R4','SUSPEND','critical',f"Douleur NRS {pain}/10 ≥ {rules['R4']['nrs_min']}/10 : suspendre l’exercice et alerter le professionnel référent.")
    if decisions:
        return decisions
    if reports:
        last = reports[-1]
        r1,r2,r3 = rules['R1'],rules['R2'],rules['R3']
        tail=reports[-r1['consecutive']:]
        if len(tail)==r1['consecutive'] and all(r['rpe']<=r1['rpe_max'] and r['pain']<=r1['pain_max'] and not r.get('danger_signs') for r in tail):
            add('R1','PROPOSE_INCREASE','low',f"Deux séances à RPE ≤ {r1['rpe_max']} sans douleur : proposition +{r1['proposed_increase_percent']} % de marche, validation humaine obligatoire.",proposed_increase_percent=r1['proposed_increase_percent'])
        if r2['rpe_min'] <= last['rpe'] <= r2['rpe_max']:
            add('R2','MAINTAIN','low',f"RPE {last['rpe']}/10 entre {r2['rpe_min']} et {r2['rpe_max']} : maintenir la charge.")
        tail=reports[-r3['consecutive']:]
        if len(tail)==r3['consecutive'] and all(r['rpe']>=r3['rpe_min'] for r in tail):
            add('R3','REVIEW_REDUCTION','high','Deux séances à RPE élevé : réduction à définir avec l’encadrant. Amplitude non fournie, aucune valeur inventée.')
    if inactive_days >= rules['R5']['human_contact_days']:
        add('R5','HUMAN_CONTACT','high',f'{inactive_days} jours sans séance : contact humain requis.')
    elif inactive_days >= rules['R5']['reminder_days']:
        add('R5','REMINDER','medium',f'{inactive_days} jours sans séance : rappel interne.')
    if t0 is not None and t1 is not None:
        if goal is None:
            add('R6','MISSING_GOAL','medium','Objectif individuel absent : décision de préparation impossible.')
        elif t1>t0 and t1>=goal:
            add('R6','PROPOSE_COMPLETION','low','6MWT amélioré et objectif atteint : fin proposée, à confirmer humainement.')
        else:
            add('R6','REVIEW_NEW_CYCLE','medium','Amélioration et objectif non réunis : nouveau cycle à examiner humainement.')
    return decisions
