import os,copy
from datetime import datetime,timezone
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select,inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DBSession
from backend.core.database import get_db,flush
from backend.core.security import staff,admin,principal,token,passwords
from backend.models import User,Pilgrim,SupervisorAssignment,Assessment,Exercise,Program,ProgramPlan,Session,SessionReport,Alert,Intervention,RuleExecution,AuditLog,RuleConfiguration,DailyCheckin,utcnow
from backend.schemas import Login,ReportIn,InterventionIn,AssessmentIn,MobileAssessmentDraftIn,UserIn,PilgrimIn,AssignmentIn,ProgramIn,PlanIn,IntakeIn,CheckinIn,DangerIn,RuleDraftIn
from backend.services.workflow import scope,access,audit,execute,inactive_days
from backend.schemas.platform import EventIn
from backend.services.mobile_writes import mobile_write, receipt_key
from backend.services.mobile_schedule import parent_for, available_actions
from backend.services.platform_notifications import notify_responsible
from backend.models import JourneySession, SessionEvent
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
        phases=list(db.scalars(select(Assessment.phase).where(Assessment.pilgrim_id==p.id)))
        result.append({**record(p),'assessment_phases':phases,'inactive_days':inactive_days(db,p),'planned':sum(s.status=='planned' for s in sessions),'missed':sum(s.status=='planned' and s.scheduled_at.date()<utcnow().date() for s in sessions),'completed':sum(s.status in ('completed','stopped') for s in sessions),'total':len(sessions),'alerts':len(alerts),'priority':'critical' if any(a.priority=='critical' for a in alerts) else 'high' if alerts else 'low','last_rpe':reports[0].rpe if reports else None,'last_pain':reports[0].pain if reports else None})
    return result
@router.get('/pilgrims/{pid}')
def detail(pid:int,user=Depends(staff),db:DBSession=Depends(get_db)):
    p=access(db,user,pid)
    return {**record(p),'sessions':[record(x) for x in db.scalars(select(Session).where(Session.pilgrim_id==pid).order_by(Session.scheduled_at.desc()))],
      'reports':[record(x) for x in db.scalars(select(SessionReport).join(Session).where(Session.pilgrim_id==pid).order_by(SessionReport.id))],
      'assessments':[record(x) for x in db.scalars(select(Assessment).where(Assessment.pilgrim_id==pid))],
      'executions':[record(x) for x in db.scalars(select(RuleExecution).where(RuleExecution.pilgrim_id==pid).order_by(RuleExecution.id.desc()))],
      'checkins':[record(x) for x in db.scalars(select(DailyCheckin).where(DailyCheckin.pilgrim_id==pid))],
      'reviews':[{**record(a),'interventions':[record(i) for i in db.scalars(select(Intervention).where(Intervention.alert_id==a.id))]} for a in db.scalars(select(Alert).where(Alert.pilgrim_id==pid))]}

@router.patch('/pilgrims/{pid}/intake')
def update_intake(pid:int,body:IntakeIn,user=Depends(staff),db:DBSession=Depends(get_db)):
    access(db,user,pid)
    person=db.scalar(select(Pilgrim).where(Pilgrim.id==pid).with_for_update().execution_options(populate_existing=True))
    if not person.consent: raise HTTPException(409,'Consentement requis avant de recueillir les déclarations.')
    person.intake={**(person.intake or {}),**body.model_dump(),'recorded_by':user.id,'recorded_at':utcnow().isoformat()}
    audit(db,user.id,'INTAKE_RECORDED',pid); commit(db); return record(person)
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
    a=Assessment(pilgrim_id=pid,author_id=user.id,phase=body.phase,results=body.model_dump(exclude={'phase'})); db.add(a); flush(db)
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

@router.get('/program-plans')
def plans(user=Depends(staff),db:DBSession=Depends(get_db)):
    ids=list(db.scalars(scope(db,user).with_only_columns(Pilgrim.id)))
    return [record(x) for x in db.scalars(select(ProgramPlan).where(ProgramPlan.pilgrim_id.in_(ids)).order_by(ProgramPlan.id.desc()))]

def validate_plan(body,db):
    for item in body.schedule:
        if not db.get(Exercise,item.exercise_id): raise HTTPException(422,'Activité inconnue dans le référentiel.')
    dates=[s.scheduled_at for s in body.schedule]
    if (max(dates)-min(dates)).days>=body.weeks*7: raise HTTPException(422,'Le calendrier dépasse la durée du programme.')

@router.post('/program-plans')
def create_plan(body:PlanIn,user=Depends(staff),db:DBSession=Depends(get_db)):
    access(db,user,body.pilgrim_id); validate_plan(body,db)
    plan=ProgramPlan(author_id=user.id,**body.model_dump(exclude={'revision','schedule'}),schedule=[s.model_dump(mode='json') for s in body.schedule])
    db.add(plan); audit(db,user.id,'PROGRAM_DRAFT_SAVED',body.pilgrim_id); commit(db); return record(plan)

@router.patch('/program-plans/{plan_id}')
def update_plan(plan_id:int,body:PlanIn,user=Depends(staff),db:DBSession=Depends(get_db)):
    plan=db.scalar(select(ProgramPlan).where(ProgramPlan.id==plan_id).with_for_update())
    if not plan: raise HTTPException(404,'Programme introuvable.')
    access(db,user,plan.pilgrim_id); access(db,user,body.pilgrim_id)
    if plan.status!='draft' or plan.revision!=body.revision: raise HTTPException(409,'Programme publié ou modifié. Rechargez la liste et créez une nouvelle version.')
    validate_plan(body,db)
    for key,value in body.model_dump(exclude={'revision','schedule'}).items(): setattr(plan,key,value)
    plan.schedule=[s.model_dump(mode='json') for s in body.schedule]; plan.revision+=1
    audit(db,user.id,'PROGRAM_DRAFT_UPDATED',plan.pilgrim_id,plan_id=plan.id); commit(db); return record(plan)

@router.post('/program-plans/{plan_id}/publish')
def publish_plan(plan_id:int,user=Depends(staff),db:DBSession=Depends(get_db)):
    plan=db.scalar(select(ProgramPlan).where(ProgramPlan.id==plan_id).with_for_update())
    if not plan: raise HTTPException(404,'Programme introuvable.')
    person=access(db,user,plan.pilgrim_id)
    if not user.clinical_authority: raise HTTPException(403,'Publication réservée à une personne habilitée.')
    if person.suspended or not person.consent: raise HTTPException(409,'Consentement requis et dossier non suspendu pour publier.')
    if plan.status!='draft': raise HTTPException(409,'Programme déjà publié.')
    for item in plan.schedule:
        exercise=db.get(Exercise,item['exercise_id'])
        if not exercise or exercise.status!='VALIDATED': raise HTTPException(409,'Chaque activité doit être validée médicalement. Le catalogue de démonstration reste en attente.')
        if datetime.fromisoformat(item['scheduled_at']).date()<utcnow().date(): raise HTTPException(409,'Choisissez des dates à venir avant publication.')
    # Publish atomically into the existing mobile session contract. Previous sessions/history are retained.
    program=Program(name=plan.name,exercise_ids=list({s['exercise_id'] for s in plan.schedule}),demo_only=True); db.add(program); flush(db)
    for item in plan.schedule:
        db.add(Session(pilgrim_id=person.id,exercise_id=item['exercise_id'],scheduled_at=datetime.fromisoformat(item['scheduled_at']).astimezone(timezone.utc),target_seconds=item['target_seconds'],instructions=item['instructions'] or None))
    person.program_id=program.id; plan.status='published'; plan.revision+=1
    audit(db,user.id,'PROGRAM_PUBLISHED',person.id,plan_id=plan.id,program_id=program.id); commit(db); return record(plan)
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
    from backend.services.allocation import allocation_lock,promote
    allocation_lock(db)
    u=User(email=body.email.lower(),name=body.name,password_hash=passwords.hash(body.password),role='ENCADRANT',clinical_authority=False); db.add(u)
    flush(db); promote(db,user.id,locked=True)
    audit(db,user.id,'SUPERVISOR_CREATED',email=u.email); commit(db); return record(u)
@router.patch('/users/{uid}/active')
def toggle_user(uid:int,user=Depends(admin),db:DBSession=Depends(get_db)):
    from backend.services.allocation import allocation_lock,rebalance_deactivated,promote
    allocation_lock(db)
    u=db.get(User,uid)
    if not u or u.role!='ENCADRANT': raise HTTPException(404,'Encadrant introuvable.')
    u.active=not u.active; flush(db)
    if not u.active: rebalance_deactivated(db,u,user.id)
    else: promote(db,user.id,locked=True)
    audit(db,user.id,'ACCOUNT_STATUS',target_id=uid,active=u.active); commit(db); return record(u)
@router.post('/pilgrims')
def create_pilgrim(body:PilgrimIn,user=Depends(admin),db:DBSession=Depends(get_db)):
    from backend.services.allocation import allocation_lock,allocate
    allocation_lock(db)
    supervisor=db.get(User,body.supervisor_id)
    if not supervisor or supervisor.role!='ENCADRANT' or not supervisor.active: raise HTTPException(422,'Encadrant actif requis.')
    p=Pilgrim(name=body.name,age=body.age,city=body.city); db.add(p); flush(db)
    allocate(db,p.id,supervisor.id,user.id,locked=True)
    audit(db,user.id,'PILGRIM_CREATED',p.id); commit(db); return record(p)
@router.post('/pilgrims/{pid}/assignment')
def assign(pid:int,body:AssignmentIn,user=Depends(admin),db:DBSession=Depends(get_db)):
    from backend.services.allocation import allocate
    access(db,user,pid)
    allocate(db,pid,body.supervisor_id,user.id)
    commit(db); return {'ok':True}
@router.get('/mobile/{pid}')
def mobile(pid:int,p=Depends(principal),db:DBSession=Depends(get_db)):
    from backend.api.enrollment import mobile_cohort
    mobile_access(p,pid); person=db.get(Pilgrim,pid)
    sessions=list(db.scalars(select(Session).where(Session.pilgrim_id==pid).order_by(Session.scheduled_at.desc(),Session.id.desc())))
    return {**record(person),'cohort':mobile_cohort(db,pid),'safety':{'nrs_stop':next(r['nrs_min'] for r in CONFIG['rules'] if r['id']=='R4'),'version':CONFIG['version'],'status':CONFIG['status']},'sessions':[{**record(s),'exercise':{**record(db.get(Exercise,s.exercise_id)),**({'instructions':s.instructions} if s.instructions else {})}} for s in sessions],
            'reports':[record(r) for r in db.scalars(select(SessionReport).join(Session).where(Session.pilgrim_id==pid))],
            'assessments':[record(a) for a in db.scalars(select(Assessment).where(Assessment.pilgrim_id==pid))],
            'alerts':[record(a) for a in db.scalars(select(Alert).where(Alert.pilgrim_id==pid,Alert.status=='open'))]}
@router.post('/mobile/{pid}/consent')
@mobile_write
def consent(pid:int,p=Depends(principal),db:DBSession=Depends(get_db),key=Depends(receipt_key)):
    mobile_access(p,pid); person=db.get(Pilgrim,pid); person.consent=True
    audit(db,None,'CONSENT_GIVEN',pid,version='1.0',at=utcnow().isoformat()); flush(db); return {'consent':True}
@router.post('/mobile/{pid}/checkin')
@mobile_write
def checkin(pid:int,body:CheckinIn,p=Depends(principal),db:DBSession=Depends(get_db),key=Depends(receipt_key)):
    mobile_access(p,pid); person=db.get(Pilgrim,pid)
    if not person.consent: raise HTTPException(409,'Consentement requis.')
    db.add(DailyCheckin(pilgrim_id=pid,state=body.state))
    alert = None
    if body.state == 'help':
        alert = Alert(pilgrim_id=pid, rule='HELP', priority='high',
                      reason='Le pèlerin demande une aide humaine.', action='HUMAN_CONTACT', ai={})
        db.add(alert)
        flush(db)
        notify_responsible(db, pid, 'help_requested', 'طلب مساعدة', alert_id=alert.id)
    audit(db, None, 'DAILY_CHECKIN', pid, state=body.state)
    return {'ok': True, 'alert': {'id': alert.id, 'state': 'open', 'acknowledged': False} if alert else None}

@router.post('/mobile/{pid}/assessment-draft')
@mobile_write
def mobile_assessment_draft(pid:int,body:MobileAssessmentDraftIn,p=Depends(principal),db:DBSession=Depends(get_db),key=Depends(receipt_key)):
    mobile_access(p,pid)
    person=db.scalar(select(Pilgrim).where(Pilgrim.id==pid).with_for_update())
    if not person.consent: raise HTTPException(409,'Consentement requis.')
    results=body.model_dump(exclude_none=True)
    if not results: raise HTTPException(422,'Au moins une mesure est requise.')
    # Self/companion entry is a draft. Only the existing authorized specialist
    # assessment endpoint can create an Assessment or trigger progression rules.
    draft={'results':results,'status':'PENDING_REVIEW','recorded_at':utcnow().isoformat()}
    person.intake={**(person.intake or {}),'assessment_draft':draft}
    audit(db,None,'ASSESSMENT_DRAFT_SUBMITTED',pid,measurements=list(results))
    flush(db)
    return draft
@router.post('/mobile/{pid}/sessions/{sid}/report')
@mobile_write
def report(pid:int,sid:int,body:ReportIn,p=Depends(principal),db:DBSession=Depends(get_db),key=Depends(receipt_key)):
    mobile_access(p,pid); person=db.scalar(select(Pilgrim).where(Pilgrim.id==pid).with_for_update())
    if not person.consent: raise HTTPException(409,'Consentement requis.')
    s=db.scalar(select(Session).where(Session.id==sid,Session.pilgrim_id==pid).with_for_update())
    if not s: raise HTTPException(404,'Séance introuvable.')
    if 'report' not in available_actions(db, person, s, parent=parent_for(db, s)):
        raise HTTPException(409, 'Session reporting unavailable')
    if person.suspended: raise HTTPException(409,'Programme suspendu. Contactez votre encadrant.')
    r=SessionReport(session_id=sid,**body.model_dump()); db.add(r); flush(db)
    decisions=execute(db,person,report=r,danger_signs=body.danger_signs,observed_pain=body.pain)
    s.status='stopped' if person.suspended else 'completed'
    audit(db,None,'SESSION_REPORTED',pid,session_id=sid); flush(db)
    return {'report':record(r),'decisions':decisions,'suspended':person.suspended,'message':'توقف على التمرين وتاصل بالمؤطر' if person.suspended else 'تسجلات الحصة ديالك'}

@router.post('/mobile/{pid}/danger')
@mobile_write
def danger_signal(pid:int,body:DangerIn,p=Depends(principal),db:DBSession=Depends(get_db),key=Depends(receipt_key)):
    mobile_access(p,pid); person=db.scalar(select(Pilgrim).where(Pilgrim.id==pid).with_for_update())
    if not person.consent: raise HTTPException(409,'Consentement requis.')
    threshold = next(rule['nrs_min'] for rule in CONFIG['rules'] if rule['id'] == 'R4')
    if not body.signs and (body.pain is None or body.pain < threshold):
        raise HTTPException(422, 'A configured danger sign or stop-level pain is required')
    session = None
    if body.session:
        model = JourneySession if body.session.source == 'journey' else Session
        session = db.scalar(select(model).where(model.id == body.session.id, model.pilgrim_id == pid).with_for_update())
        if not session:
            raise HTTPException(404, 'Session not found')
    decisions = execute(db, person, danger_signs=body.signs, observed_pain=body.pain)
    flush(db)
    journey = session if isinstance(session, JourneySession) else parent_for(db, session) if session else None
    if journey and journey.status not in ('interrupted', 'completed'):
        journey.status = 'interrupted'
        db.add(SessionEvent(session_id=journey.id, type='interrupt', reason='Safety stop'))
        for sid in journey.legacy_session_ids:
            child = db.get(Session, sid)
            if child and child.status not in ('completed', 'stopped'):
                child.status = 'stopped'
    elif session and isinstance(session, Session) and session.status != 'completed':
        session.status = 'stopped'
    alert = db.scalar(select(Alert).where(Alert.pilgrim_id == pid, Alert.rule == decisions[0]['rule'],
                      Alert.status == 'open').order_by(Alert.id.desc()).limit(1))
    if alert:
        if journey:
            alert.ai = {**alert.ai, 'journey_session_id': journey.id}
        notify_responsible(db, pid, 'health_alert', 'تنبيه سلامة', alert_id=alert.id,
                           **({'session_id': journey.id} if journey else {}))
    audit(db, None, 'DANGER_DECLARED', pid, **body.model_dump(exclude_none=True))
    from backend.services.mobile_views import pilgrim_alert
    return {'suspended': person.suspended, 'decisions': decisions,
            'alert': pilgrim_alert(db, alert) if alert else None}


@router.post('/mobile/{pid}/sessions/{sid}/events')
@mobile_write
def legacy_session_event(pid: int, sid: int, body: EventIn, p=Depends(principal),
                         db: DBSession = Depends(get_db), key=Depends(receipt_key)):
    person = db.get(Pilgrim, pid)
    session = db.scalar(select(Session).where(Session.id == sid, Session.pilgrim_id == pid).with_for_update())
    if not session:
        raise HTTPException(404, 'Session not found')
    if body.type not in available_actions(db, person, session, parent=parent_for(db, session)):
        raise HTTPException(409, 'Session action unavailable')
    if body.type == 'rest' and body.seconds is None:
        raise HTTPException(422, 'Rest duration is required')
    session.status = {'pause': 'paused', 'rest': 'resting', 'resume': 'planned', 'interrupt': 'stopped'}[body.type]
    audit(db, None, 'LEGACY_SESSION_EVENT', pid, session_id=sid, **body.model_dump())
    if body.type == 'interrupt':
        notify_responsible(db, pid, 'session_interrupted', 'تم إيقاف حصة', body.reason, legacy_session_id=sid)
    return {'session_id': sid, 'status': session.status, 'type': body.type}
