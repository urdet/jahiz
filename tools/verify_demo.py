"""Read-only verification of the isolated end-to-end demonstration database."""
import json
from sqlalchemy import create_engine,select
from sqlalchemy.orm import Session
from backend.models import Pilgrim,Alert,Intervention,SessionReport,Session as ExerciseSession
with Session(create_engine('sqlite:///./tmp/e2e.db')) as db:
    pilgrim=db.get(Pilgrim,1)
    alert=db.scalar(select(Alert).where(Alert.pilgrim_id==1,Alert.rule=='R4'))
    report=db.scalar(select(SessionReport).join(ExerciseSession).where(ExerciseSession.pilgrim_id==1,SessionReport.pain==4))
    intervention=db.scalar(select(Intervention).where(Intervention.alert_id==alert.id,Intervention.outcome=='referred'))
    assert pilgrim.suspended and alert.status=='closed' and report and intervention
    print(json.dumps({'suspended':pilgrim.suspended,'report_id':report.id,'pain':report.pain,'rule':alert.rule,'alert_status':alert.status,'intervention_id':intervention.id,'outcome':intervention.outcome},indent=2))
