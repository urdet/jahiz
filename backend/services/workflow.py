from datetime import datetime,timezone
from fastapi import HTTPException
from sqlalchemy import select,or_,update
from backend.models import Pilgrim,SupervisorAssignment,Session,SessionReport,Alert,RuleExecution,AuditLog,Assessment,CohortMember,CohortSupervisor
from backend.rules.engine import CONFIG,evaluate
from backend.ai.prioritizer import prioritize

def scope(db,user):
    q=select(Pilgrim)
    if user.role!='ADMIN': q=q.where(or_(Pilgrim.id.in_(select(SupervisorAssignment.pilgrim_id).where(SupervisorAssignment.supervisor_id==user.id)),Pilgrim.id.in_(select(CohortMember.pilgrim_id).join(CohortSupervisor,CohortSupervisor.cohort_id==CohortMember.cohort_id).where(CohortSupervisor.supervisor_id==user.id))))
    return q
def access(db,user,pid):
    p=db.scalar(scope(db,user).where(Pilgrim.id==pid))
    if not p: raise HTTPException(404,'Dossier introuvable.')
    return p
def audit(db,actor,action,pid=None,**details):
    db.add(AuditLog(actor_id=actor,action=action,pilgrim_id=pid,details=details))
def history(db,pid):
    return list(db.scalars(select(SessionReport).join(Session).where(Session.pilgrim_id==pid).order_by(Session.scheduled_at,Session.id)))
def execute(db,p,*,actor=None,report=None,danger_signs=(),observed_pain=None,inactive_days=0,assessment=False):
    # All entry points serialize deterministic decisions for a dossier. Reload
    # after acquiring the lock so a concurrent suspension cannot be overlooked.
    if db.bind.dialect.name=='sqlite':
        db.execute(update(Pilgrim).where(Pilgrim.id==p.id).values(suspended=Pilgrim.suspended))
    p=db.scalar(select(Pilgrim).where(Pilgrim.id==p.id).with_for_update().execution_options(populate_existing=True))
    reports=history(db,p.id)
    values=[dict(rpe=r.rpe,pain=r.pain,danger_signs=r.danger_signs) for r in reports]
    args={'danger_signs':list(danger_signs),'inactive_days':inactive_days}
    if observed_pain is not None:
        args['observed_pain'] = observed_pain
    if assessment:
        assessments={a.phase:a.results for a in db.scalars(select(Assessment).where(Assessment.pilgrim_id==p.id))}
        args.update(t0=assessments.get('T0',{}).get('walk_m'),t1=assessments.get('T1',{}).get('walk_m'),goal=assessments.get('T0',{}).get('goal_m'))
    decisions=evaluate(values,**args)
    # A prior suspension cannot be undone by an innocuous later report.
    if p.suspended:
        decisions=[d for d in decisions if d['action'] not in ('PROPOSE_INCREASE','MAINTAIN','PROPOSE_COMPLETION')]
    db.add(RuleExecution(pilgrim_id=p.id,version=CONFIG['version'],inputs={'reports':values,**args},decisions=decisions))
    for d in decisions:
        if d['action']=='SUSPEND': p.suspended=True
        if d['action']=='MAINTAIN': continue
        duplicate=db.scalar(select(Alert).where(Alert.pilgrim_id==p.id,Alert.rule==d['rule'],Alert.action==d['action'],Alert.status=='open'))
        if duplicate: continue
        last=values[-1] if values else {}
        ai=prioritize(pain=observed_pain if observed_pain is not None else last.get('pain',0),rpe=last.get('rpe',0),inactive_days=inactive_days,danger=bool(danger_signs),safety=d['action']=='SUSPEND')
        db.add(Alert(pilgrim_id=p.id,rule=d['rule'],priority=d['priority'],reason=d['reason'],action=d['action'],ai=ai))
        audit(db,actor,'AI_PRIORITIZATION',p.id,model=ai['model'],score=ai['score'],safety_override=ai['safety_override'])
    audit(db,actor,'RULES_EVALUATED',p.id,version=CONFIG['version'],rules=[d['rule'] for d in decisions])
    return decisions
def inactive_days(db,p):
    latest=db.scalar(select(Session.scheduled_at).where(Session.pilgrim_id==p.id,Session.status.in_(['completed','stopped'])).order_by(Session.scheduled_at.desc()).limit(1)) or p.created_at
    return max(0,(datetime.now(timezone.utc).date()-latest.date()).days)
