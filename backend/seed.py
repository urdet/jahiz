"""Idempotent, explicitly invoked synthetic dataset. Never runs in app startup."""
from datetime import timedelta
from sqlalchemy import select, text
from backend.core.database import SessionLocal
from backend.core.seed_sequences import ALIGN_DEMO_SEQUENCES
from backend.core.security import passwords
from backend.models import User,Pilgrim,SupervisorAssignment,Exercise,Program,Session,SessionReport,Assessment,RuleConfiguration,utcnow
from backend.rules.engine import CONFIG
from backend.services.workflow import execute
DEMO_PASSWORD='Jahiz-Demo-2026!'
def seed(db):
    if db.scalar(select(User.id).limit(1)): return
    for i,(email,name,role,clinical) in enumerate([
        ('admin@jahiz.example','Administration JAHIZ','ADMIN',False),
        ('encadrant@jahiz.example','Salma El Amrani','ENCADRANT',True),
        ('encadrant2@jahiz.example','Youssef Bennis','ENCADRANT',False)],1):
        db.add(User(id=i,email=email,name=name,role=role,clinical_authority=clinical,password_hash=passwords.hash(DEMO_PASSWORD)))
    exercises=[('Marche progressive','المشي المتدرج','مشي متدرج حتى مدة طواف وسعي متتاليين'),('Station debout','الوقوف','وقوف متدرج المدة مع تحويل الوزن'),('Lever du sol','النهوض من الأرض','النهوض من الأرض بمساعدة ثم دونها'),('Équilibre et déplacement','التوازن والتنقل','منحدرات ودرج وتمارين توازن'),('Lever de chaise — test 30 s','الوقوف من الكرسي','الوقوف من الكرسي 30 ثانية')]
    for i,(name,ar,instructions) in enumerate(exercises,1):
        db.add(Exercise(id=i,name=name,name_ar=ar,instructions=instructions,source=f'Guide du parcours et préparation fonctionnelle, p.{25 if i==5 else 24} ; exemples à valider par un spécialiste'))
    db.add(Program(id=1,name='Préparation fonctionnelle · simulation',exercise_ids=[1,2,3,4],demo_only=True))
    db.add(RuleConfiguration(version=CONFIG['version'],payload=CONFIG)); db.flush()
    names=[('Ahmed El Fassi',67,'Settat'),('Fatima Bennani',64,'Casablanca'),('Mohamed Alaoui',72,'Rabat'),('Aïcha Idrissi',61,'Settat'),('Abdelkader Tazi',75,'Fès'),('Khadija Amrani',69,'Marrakech'),('Hassan Berrada',66,'Rabat'),('Zohra Mansouri',70,'Settat'),('Omar Lahlou',63,'Fès'),('Malika Saïdi',68,'Casablanca'),('Ali Naciri',74,'Rabat'),('Rachida Ziani',59,'Settat')]
    now=utcnow()
    for i,(name,age,city) in enumerate(names,1):
        db.add(Pilgrim(id=i,name=name,age=age,city=city,consent=i!=1,program_id=1,created_at=now-timedelta(days=10)))
        db.flush()
        db.add(SupervisorAssignment(pilgrim_id=i,supervisor_id=2 if i<=10 else 3))
        db.add(Assessment(pilgrim_id=i,author_id=2 if i<=10 else 3,phase='T0',results={'walk_m':260+i*9,'goal_m':380+i*5,'tug_seconds':10+i/2,'chair_reps':7+i%5}))
        for day in range(6,0,-1):
            if i in (3,8) and day<4: continue
            s=Session(pilgrim_id=i,exercise_id=1,scheduled_at=now-timedelta(days=day),status='completed')
            db.add(s); db.flush()
            db.add(SessionReport(session_id=s.id,rpe=3+i%5,pain=0,elapsed_seconds=0,danger_signs=[]))
        db.add(Session(pilgrim_id=i,exercise_id=1,scheduled_at=now,status='planned'))
    db.flush()
    # Preexisting synthetic priority cases, separate from Ahmed's live scenario.
    p=db.get(Pilgrim,2); reports=list(db.scalars(select(SessionReport).join(Session).where(Session.pilgrim_id==2).order_by(Session.id)))
    reports[-1].pain=4; db.flush(); execute(db,p)
    execute(db,db.get(Pilgrim,3),inactive_days=3)
    execute(db,db.get(Pilgrim,8),inactive_days=3)
    if db.get_bind().dialect.name == 'postgresql':
        db.execute(text(ALIGN_DEMO_SEQUENCES))
    db.commit()
if __name__=='__main__':
    with SessionLocal() as db: seed(db)
