import os,copy
from datetime import datetime,timezone
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select,inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DBSession
from backend.core.database import get_db
from backend.core.security import staff,admin,principal,token,passwords
from backend.models import User,Pilgrim,SupervisorAssignment,Assessment,Exercise,Program,Session,SessionReport,Alert,Intervention,RuleExecution,AuditLog,RuleConfiguration,DailyCheckin,utcnow
from backend.schemas import Login,ReportIn,InterventionIn,AssessmentIn,UserIn,PilgrimIn,AssignmentIn,ProgramIn,CheckinIn,DangerIn,RuleDraftIn
from backend.services.workflow import scope,access,audit,execute,inactive_days
from backend.rules.engine import CONFIG
from backend.ai.prioritizer import MODEL
router=APIRouter()
def record(obj):
    return {c.key:getattr(obj,c.key) for c in inspect(obj).mapper.column_attrs if c.key!='password_hash'}
def commit(db):
    try: db.commit()
    except IntegrityError:
        db.rollback(); raise HTTPException(409,'Cet enregistrement existe déjà ou a été modifié. Actualisez la page.')
def mobile_access(p,pid):
    if p.get('kind')!='pilgrim' or int(p['sub'])!=pid: raise HTTPException(403,'Accès mobile limité à votre dossier.')
@router.post('/auth/login',tags=['Authentification'])
def login(body:Login,db:DBSession=Depends(get_db)):
    user=db.scalar(select(User).where(User.email==body.email.lower()))
    if not user or not user.active or not passwords.verify(body.password,user.password_hash): raise HTTPException(401,'Identifiants incorrects.')
    audit(db,user.id,'LOGIN'); commit(db)
    return {'access_token':token(user.id),'token_type':'bearer','user':record(user)}
@router.get('/auth/me')
def me(user=Depends(staff)): return record(user)
@router.post('/demo/mobile-login')
def mobile_login(body:Login,db:DBSession=Depends(get_db)):
    if os.getenv('DEMO_MODE','false').lower()!='true': raise HTTPException(404,'Mode démo désactivé.')
    user=db.scalar(select(User).where(User.email==body.email))
    if not user or not user.active or not passwords.verify(body.password,user.password_hash): raise HTTPException(401,'Identifiants incorrects.')
    # Dedicated demo account maps only to Ahmed, never accepts a caller-chosen pilgrim.
    if user.email!='encadrant@jahiz.example': raise HTTPException(403,'Compte de démonstration requis.')
    audit(db,user.id,'DEMO_MOBILE_TOKEN',1); commit(db)
    return {'access_token':token(1,'pilgrim'),'pilgrim_id':1}
@router.get('/pilgrims',tags=['Dossiers'])
def pilgrims(user=Depends(staff),db:DBSession=Depends(get_db)):
    result=[]
    for p in db.scalars(scope(db,user).order_by(Pilgrim.id)):
        sessions=list(db.scalars(select(Session).where(Session.pilgrim_id==p.id)))
        alerts=list(db.scalars(select(Alert).where(Alert.pilgrim_id==p.id,Alert.status=='open')))
        reports=list(db.scalars(select(SessionReport).join(Session).where(Session.pilgrim_id==p.id).order_by(Session.id.desc())))
        result.append({**record(p),'completed':sum(s.status in ('completed','stopped') for s in sessions),'total':len(sessions),'alerts':len(alerts),'priority':'critical' if any(a.priority=='critical' for a in alerts) else 'high' if alerts else 'low','last_rpe':reports[0].rpe if reports else None,'last_pain':reports[0].pain if reports else None})
    return result
@router.get('/pilgrims/{pid}')
def detail(pid:int,user=Depends(staff),db:DBSession=Depends(get_db)):
    p=access(db,user,pid)
    return {**record(p),'sessions':[record(x) for x in db.scalars(select(Session).where(Session.pilgrim_id==pid).order_by(Session.scheduled_at.desc()))],
      'reports':[record(x) for x in db.scalars(select(SessionReport).join(Session).where(Session.pilgrim_id==pid).order_by(SessionReport.id))],
      'assessments':[record(x) for x in db.scalars(select(Assessment).where(Assessment.pilgrim_id==pid))],
      'executions':[record(x) for x in db.scalars(select(RuleExecution).where(RuleExecution.pilgrim_id==pid).order_by(RuleExecution.id.desc()))],
      'checkins':[record(x) for x in db.scalars(select(DailyCheckin).where(DailyCheckin.pilgrim_id==pid))]}
@router.get('/alerts',tags=['Alertes'])
def alerts(user=Depends(staff),db:DBSession=Depends(get_db)):
    ids=list(db.scalars(scope(db,user).with_only_columns(Pilgrim.id)))
    rows=list(db.scalars(select(Alert).where(Alert.pilgrim_id.in_(ids))))
    rank={'critical':0,'high':1,'medium':2,'low':3}
    rows.sort(key=lambda a:(a.status!='open',rank[a.priority],-a.ai.get('score',0),-a.id))
    return [{**record(a),'pilgrim_name':db.get(Pilgrim,a.pilgrim_id).name,'interventions':[record(i) for i in db.scalars(select(Intervention).where(Intervention.alert_id==a.id))]} for a in rows]
@router.post('/alerts/{aid}/interventions')
def intervene(aid:int,body:InterventionIn,user=Depends(staff),db:DBSession=Depends(get_db)):
    a=db.get(Alert,aid)
    if not a: raise HTTPException(404,'Alerte introuvable.')
    p=access(db,user,a.pilgrim_id)
    if a.status!='open': raise HTTPException(409,'Cette alerte est déjà clôturée.')
    if body.outcome=='approve':
        if not user.clinical_authority: raise HTTPException(403,'Habilitation professionnelle requise ; le rôle Admin ne suffit pas.')
        if a.action not in ('PROPOSE_INCREASE','PROPOSE_COMPLETION'): raise HTTPException(422,'Cette alerte ne porte pas de proposition approuvable.')
        if p.suspended: raise HTTPException(409,'Dossier suspendu : aucune progression autorisée.')
    if a.action=='SUSPEND' and body.outcome=='approve': raise HTTPException(409,'Un arrêt ne peut pas être contourné.')
    i=Intervention(alert_id=aid,author_id=user.id,note=body.note,outcome=body.outcome); db.add(i)
    if body.outcome in ('resolved','referred','approve','reject'): a.status='closed'
    # Closing an alert records follow-up, never releases a suspension or changes load.
    audit(db,user.id,'INTERVENTION_RECORDED',p.id,alert_id=aid,outcome=body.outcome); commit(db)
    return record(i)
@router.post('/pilgrims/{pid}/assessments')
def assess(pid:int,body:AssessmentIn,user=Depends(staff),db:DBSession=Depends(get_db)):
    p=access(db,user,pid)
    if not user.clinical_authority: raise HTTPException(403,'Évaluation réservée à une personne habilitée.')
    if db.scalar(select(Assessment).where(Assessment.pilgrim_id==pid,Assessment.phase==body.phase)): raise HTTPException(409,'Cette évaluation existe déjà.')
    a=Assessment(pilgrim_id=pid,author_id=user.id,phase=body.phase,results=body.model_dump(exclude={'phase'})); db.add(a); db.flush()
    decisions=execute(db,p,actor=user.id,assessment=True)
    audit(db,user.id,'ASSESSMENT_RECORDED',pid,phase=body.phase); commit(db)
    return {'assessment':record(a),'decisions':decisions}
@router.get('/programs')
def programs(user=Depends(staff),db:DBSession=Depends(get_db)):
    return {'programs':[record(x) for x in db.scalars(select(Program))],'exercises':[record(x) for x in db.scalars(select(Exercise))]}
@router.post('/pilgrims/{pid}/program')
def assign_program(pid:int,body:ProgramIn,user=Depends(staff),db:DBSession=Depends(get_db)):
    p=access(db,user,pid)
    if p.suspended: raise HTTPException(409,'Programme suspendu : suivi professionnel requis.')
    if not db.get(Program,body.program_id): raise HTTPException(404,'Programme introuvable.')
    p.program_id=body.program_id; audit(db,user.id,'PROGRAM_ASSIGNED',pid,program_id=body.program_id); commit(db); return record(p)
@router.post('/follow-up/inactivity')
def scan_inactivity(user=Depends(staff),db:DBSession=Depends(get_db)):
    count=0
    for p in db.scalars(scope(db,user)):
        execute(db,p,actor=user.id,inactive_days=inactive_days(db,p)); count+=1
    commit(db); return {'checked':count}
@router.get('/rules')
def rules(user=Depends(staff)): return CONFIG
@router.get('/ai/metrics')
def metrics(user=Depends(staff)): return MODEL
@router.get('/rule-configurations',dependencies=[Depends(admin)])
def configurations(db:DBSession=Depends(get_db)):
    return [record(c) for c in db.scalars(select(RuleConfiguration).order_by(RuleConfiguration.id.desc()))]
@router.post('/rule-configurations')
def propose_rules(body:RuleDraftIn,user=Depends(admin),db:DBSession=Depends(get_db)):
    allowed={'R1.rpe_max':(0,10),'R1.consecutive':(1,10),'R1.proposed_increase_percent':(1,100),'R2.rpe_min':(0,10),'R2.rpe_max':(0,10),'R3.rpe_min':(0,10),'R3.consecutive':(1,10),'R4.nrs_min':(1,10),'R5.reminder_days':(1,30),'R5.human_contact_days':(1,30)}
    payload=copy.deepcopy(CONFIG); payload['version']=body.version
    payload['reference_note']=body.reference_note; payload['activation']='DRAFT_NOT_ACTIVE'
    for key,value in body.parameters.items():
        if key not in allowed or not allowed[key][0]<=value<=allowed[key][1]: raise HTTPException(422,'Paramètre inconnu ou hors des bornes de saisie du brouillon.')
        rid,field=key.split('.'); next(r for r in payload['rules'] if r['id']==rid)[field]=value
    rules_by_id={r['id']:r for r in payload['rules']}
    if rules_by_id['R2']['rpe_min']>rules_by_id['R2']['rpe_max'] or rules_by_id['R5']['reminder_days']>=rules_by_id['R5']['human_contact_days']: raise HTTPException(422,'Brouillon incohérent : vérifier les intervalles et jours de suivi.')
    draft=RuleConfiguration(version=body.version,payload=payload); db.add(draft)
    audit(db,user.id,'RULE_CONFIGURATION_PROPOSED',version=body.version,parameters=body.parameters,reference_note=body.reference_note,status='PENDING_MEDICAL_VALIDATION'); commit(db)
    return record(draft)
@router.get('/audit')
def logs(user=Depends(staff),db:DBSession=Depends(get_db)):
    q=select(AuditLog).order_by(AuditLog.id.desc()).limit(200)
    if user.role!='ADMIN':
        ids=list(db.scalars(scope(db,user).with_only_columns(Pilgrim.id)))
        q=select(AuditLog).where(AuditLog.pilgrim_id.in_(ids)).order_by(AuditLog.id.desc()).limit(200)
    return [record(x) for x in db.scalars(q)]
@router.get('/users',dependencies=[Depends(admin)])
def users(db:DBSession=Depends(get_db)): return [record(x) for x in db.scalars(select(User))]
@router.post('/users')
def create_user(body:UserIn,user=Depends(admin),db:DBSession=Depends(get_db)):
    u=User(email=body.email.lower(),name=body.name,password_hash=passwords.hash(body.password),role='ENCADRANT',clinical_authority=False); db.add(u)
    audit(db,user.id,'SUPERVISOR_CREATED',email=u.email); commit(db); return record(u)
@router.patch('/users/{uid}/active')
def toggle_user(uid:int,user=Depends(admin),db:DBSession=Depends(get_db)):
    u=db.get(User,uid)
    if not u or u.role!='ENCADRANT': raise HTTPException(404,'Encadrant introuvable.')
    u.active=not u.active; audit(db,user.id,'ACCOUNT_STATUS',target_id=uid,active=u.active); commit(db); return record(u)
@router.post('/pilgrims')
def create_pilgrim(body:PilgrimIn,user=Depends(admin),db:DBSession=Depends(get_db)):
    supervisor=db.get(User,body.supervisor_id)
    if not supervisor or supervisor.role!='ENCADRANT' or not supervisor.active: raise HTTPException(422,'Encadrant actif requis.')
    p=Pilgrim(name=body.name,age=body.age,city=body.city); db.add(p); db.flush()
    db.add(SupervisorAssignment(pilgrim_id=p.id,supervisor_id=supervisor.id)); audit(db,user.id,'PILGRIM_CREATED',p.id); commit(db); return record(p)
@router.post('/pilgrims/{pid}/assignment')
def assign(pid:int,body:AssignmentIn,user=Depends(admin),db:DBSession=Depends(get_db)):
    access(db,user,pid); u=db.get(User,body.supervisor_id)
    if not u or u.role!='ENCADRANT' or not u.active: raise HTTPException(422,'Encadrant actif requis.')
    a=db.scalar(select(SupervisorAssignment).where(SupervisorAssignment.pilgrim_id==pid)); a.supervisor_id=u.id
    audit(db,user.id,'SUPERVISOR_ASSIGNED',pid,supervisor_id=u.id); commit(db); return {'ok':True}
@router.get('/mobile/{pid}')
def mobile(pid:int,p=Depends(principal),db:DBSession=Depends(get_db)):
    mobile_access(p,pid); person=db.get(Pilgrim,pid)
    sessions=list(db.scalars(select(Session).where(Session.pilgrim_id==pid).order_by(Session.scheduled_at.desc(),Session.id.desc())))
    return {**record(person),'safety':{'nrs_stop':next(r['nrs_min'] for r in CONFIG['rules'] if r['id']=='R4'),'version':CONFIG['version'],'status':CONFIG['status']},'sessions':[{**record(s),'exercise':record(db.get(Exercise,s.exercise_id))} for s in sessions],
            'reports':[record(r) for r in db.scalars(select(SessionReport).join(Session).where(Session.pilgrim_id==pid))],
            'assessments':[record(a) for a in db.scalars(select(Assessment).where(Assessment.pilgrim_id==pid))],
            'alerts':[record(a) for a in db.scalars(select(Alert).where(Alert.pilgrim_id==pid,Alert.status=='open'))]}
@router.post('/mobile/{pid}/consent')
def consent(pid:int,p=Depends(principal),db:DBSession=Depends(get_db)):
    mobile_access(p,pid); person=db.get(Pilgrim,pid); person.consent=True
    audit(db,None,'CONSENT_GIVEN',pid,version='1.0',at=utcnow().isoformat()); commit(db); return {'consent':True}
@router.post('/mobile/{pid}/checkin')
def checkin(pid:int,body:CheckinIn,p=Depends(principal),db:DBSession=Depends(get_db)):
    mobile_access(p,pid); person=db.get(Pilgrim,pid)
    if not person.consent: raise HTTPException(409,'Consentement requis.')
    db.add(DailyCheckin(pilgrim_id=pid,state=body.state))
    if body.state=='help': db.add(Alert(pilgrim_id=pid,rule='HELP',priority='high',reason='Le pèlerin demande une aide humaine.',action='HUMAN_CONTACT',ai={}))
    audit(db,None,'DAILY_CHECKIN',pid,state=body.state); commit(db); return {'ok':True}
@router.post('/mobile/{pid}/sessions/{sid}/report')
def report(pid:int,sid:int,body:ReportIn,p=Depends(principal),db:DBSession=Depends(get_db)):
    mobile_access(p,pid); person=db.scalar(select(Pilgrim).where(Pilgrim.id==pid).with_for_update())
    if not person.consent: raise HTTPException(409,'Consentement requis.')
    s=db.scalar(select(Session).where(Session.id==sid,Session.pilgrim_id==pid).with_for_update())
    if not s: raise HTTPException(404,'Séance introuvable.')
    if s.status!='planned': raise HTTPException(409,'Cette séance possède déjà une déclaration.')
    if person.suspended: raise HTTPException(409,'Programme suspendu. Contactez votre encadrant.')
    if s.scheduled_at.date()>datetime.now(timezone.utc).date(): raise HTTPException(409,'Séance future.')
    r=SessionReport(session_id=sid,**body.model_dump()); db.add(r); db.flush()
    decisions=execute(db,person,report=r,danger_signs=body.danger_signs)
    s.status='stopped' if person.suspended else 'completed'
    audit(db,None,'SESSION_REPORTED',pid,session_id=sid); commit(db)
    return {'report':record(r),'decisions':decisions,'suspended':person.suspended,'message':'توقف على التمرين وتاصل بالمؤطر' if person.suspended else 'تسجلات الحصة ديالك'}

@router.post('/mobile/{pid}/danger')
def danger_signal(pid:int,body:DangerIn,p=Depends(principal),db:DBSession=Depends(get_db)):
    mobile_access(p,pid); person=db.scalar(select(Pilgrim).where(Pilgrim.id==pid).with_for_update())
    if not person.consent: raise HTTPException(409,'Consentement requis.')
    decisions=execute(db,person,danger_signs=body.signs)
    audit(db,None,'DANGER_DECLARED',pid,signs=body.signs); commit(db)
    return {'suspended':True,'decisions':decisions}
