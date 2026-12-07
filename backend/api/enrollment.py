from datetime import datetime, timezone
from fastapi import Depends,HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession
from backend.core.database import get_db, flush
from backend.core.security import admin,staff,passwords,token
from backend.models import Pilgrim,PilgrimAccount,Cohort,CohortSupervisor,CohortMember,User,Session,Exercise,AuditLog,utcnow
from backend.schemas import RegistrationIn,CohortIn,CohortMemberIn,Login
from backend.services.workflow import access,audit
from backend.api.routes import router,record,commit,validate_plan

@router.post('/enrollment/register')
def register(body:RegistrationIn,db:DBSession=Depends(get_db)):
    from backend.services.allocation import allocation_lock,allocate
    allocation_lock(db)
    person=Pilgrim(name=body.name,age=body.age,city=body.city,consent=True,intake={**body.intake.model_dump(),'recorded_at':utcnow().isoformat()})
    db.add(person); flush(db)
    db.add(PilgrimAccount(email=body.email.lower(),password_hash=passwords.hash(body.password),pilgrim_id=person.id))
    flush(db)
    allocate(db,person.id,locked=True)
    audit(db,None,'SELF_REGISTERED',person.id); commit(db)
    return {'access_token':token(person.id,'pilgrim'),'pilgrim_id':person.id}

@router.post('/enrollment/login')
def pilgrim_login(body:Login,db:DBSession=Depends(get_db)):
    account=db.scalar(select(PilgrimAccount).where(PilgrimAccount.email==body.email.lower()))
    if not account or not passwords.verify(body.password,account.password_hash): raise HTTPException(401,'بيانات الدخول غير صحيحة')
    return {'access_token':token(account.pilgrim_id,'pilgrim'),'pilgrim_id':account.pilgrim_id}

def cohort_access(db,user,cid):
    c=db.scalar(select(Cohort).where(Cohort.id==cid).with_for_update())
    if not c or (user.role!='ADMIN' and not db.scalar(select(CohortSupervisor).where(CohortSupervisor.cohort_id==cid,CohortSupervisor.supervisor_id==user.id))): raise HTTPException(404,'الفئة غير موجودة')
    return c

def cohort_record(db,c):
    return {**record(c),'supervisor_ids':list(db.scalars(select(CohortSupervisor.supervisor_id).where(CohortSupervisor.cohort_id==c.id))),'member_ids':list(db.scalars(select(CohortMember.pilgrim_id).where(CohortMember.cohort_id==c.id)))}

def mobile_cohort(db,pid):
    member=db.scalar(select(CohortMember).where(CohortMember.pilgrim_id==pid))
    if not member: return None
    c=db.get(Cohort,member.cohort_id)
    return {'name':c.name,'description':c.description,'weeks':c.weeks,'supervisors':[{'name':u.name} for u in db.scalars(select(User).join(CohortSupervisor,CohortSupervisor.supervisor_id==User.id).where(CohortSupervisor.cohort_id==c.id,User.active==True))]}

@router.get('/cohorts')
def cohorts(user=Depends(staff),db:DBSession=Depends(get_db)):
    q=select(Cohort)
    if user.role!='ADMIN': q=q.where(Cohort.id.in_(select(CohortSupervisor.cohort_id).where(CohortSupervisor.supervisor_id==user.id)))
    return [cohort_record(db,c) for c in db.scalars(q)]

def validate_cohort(body,db):
    for uid in set(body.supervisor_ids):
        u=db.get(User,uid)
        if not u or not u.active or u.role!='ENCADRANT': raise HTTPException(422,'اختر مختصاً نشطاً')
    if body.schedule: validate_plan(body,db)

@router.post('/cohorts')
def create_cohort(body:CohortIn,user=Depends(admin),db:DBSession=Depends(get_db)):
    validate_cohort(body,db)
    c=Cohort(name=body.name,description=body.description,weeks=body.weeks,schedule=[s.model_dump(mode='json') for s in body.schedule]); db.add(c); flush(db)
    for uid in set(body.supervisor_ids): db.add(CohortSupervisor(cohort_id=c.id,supervisor_id=uid))
    audit(db,user.id,'COHORT_CREATED',cohort_id=c.id); commit(db); return cohort_record(db,c)

@router.patch('/cohorts/{cid}')
def update_cohort(cid:int,body:CohortIn,user=Depends(staff),db:DBSession=Depends(get_db)):
    c=cohort_access(db,user,cid); validate_cohort(body,db)
    current=set(db.scalars(select(CohortSupervisor.supervisor_id).where(CohortSupervisor.cohort_id==cid)))
    if user.role!='ADMIN' and current!=set(body.supervisor_ids): raise HTTPException(403,'تغيير المختصين من صلاحيات الإدارة')
    if c.revision!=body.revision: raise HTTPException(409,'تم تعديل الفئة. أعد تحميلها')
    for key in ('name','description','weeks'): setattr(c,key,getattr(body,key))
    c.schedule=[s.model_dump(mode='json') for s in body.schedule]; c.revision+=1
    for row in db.scalars(select(CohortSupervisor).where(CohortSupervisor.cohort_id==cid)): db.delete(row)
    flush(db)
    for uid in set(body.supervisor_ids): db.add(CohortSupervisor(cohort_id=cid,supervisor_id=uid))
    audit(db,user.id,'COHORT_UPDATED',cohort_id=cid); commit(db); return cohort_record(db,c)

@router.post('/cohorts/{cid}/members')
def add_cohort_member(cid:int,body:CohortMemberIn,user=Depends(staff),db:DBSession=Depends(get_db)):
    cohort_access(db,user,cid); person=access(db,user,body.pilgrim_id)
    if not person.intake or not person.consent: raise HTTPException(409,'الاستبيان والموافقة مطلوبان قبل التصنيف')
    member=db.scalar(select(CohortMember).where(CohortMember.pilgrim_id==person.id))
    if member: member.cohort_id=cid
    else: db.add(CohortMember(cohort_id=cid,pilgrim_id=person.id))
    audit(db,user.id,'COHORT_MEMBER_ASSIGNED',person.id,cohort_id=cid); commit(db); return {'ok':True}

@router.post('/cohorts/{cid}/publish')
def publish_cohort(cid:int,user=Depends(staff),db:DBSession=Depends(get_db)):
    c=cohort_access(db,user,cid)
    if not user.clinical_authority: raise HTTPException(403,'Publication réservée à une personne habilitée.')
    members=list(db.scalars(select(CohortMember).where(CohortMember.cohort_id==cid)))
    if not c.schedule or not members: raise HTTPException(409,'أضف الحجاج والحصص قبل النشر')
    for m in members:
        p=access(db,user,m.pilgrim_id)
        if not p.consent or p.suspended: raise HTTPException(409,'Consentement requis et dossier non suspendu pour publier.')
        previous=list(db.scalars(select(AuditLog).where(AuditLog.pilgrim_id==p.id,AuditLog.action=='COHORT_SCHEDULE_PUBLISHED')))
        if any(a.details.get('cohort_id')==cid and a.details.get('revision')==c.revision for a in previous): raise HTTPException(409,'هذا الإصدار منشور بالفعل لهذا الحاج')
    for item in c.schedule:
        ex=db.get(Exercise,item['exercise_id'])
        if not ex or ex.status!='VALIDATED' or not item['target_seconds']: raise HTTPException(409,'اعتماد الأنشطة وتحديد مدتها مطلوبان')
        if datetime.fromisoformat(item['scheduled_at']).date()<utcnow().date(): raise HTTPException(409,'اختر مواعيد قادمة')
    for m in members:
        for item in c.schedule: db.add(Session(pilgrim_id=m.pilgrim_id,exercise_id=item['exercise_id'],scheduled_at=datetime.fromisoformat(item['scheduled_at']).astimezone(timezone.utc),target_seconds=item['target_seconds'],instructions=item['instructions']))
        audit(db,user.id,'COHORT_SCHEDULE_PUBLISHED',m.pilgrim_id,cohort_id=cid,revision=c.revision)
    commit(db); return {'published':len(members)}
