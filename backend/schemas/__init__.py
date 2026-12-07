from typing import Literal
from pydantic import BaseModel,Field,ConfigDict,AwareDatetime,field_validator
class StrictModel(BaseModel):
    model_config=ConfigDict(extra='forbid')
class Login(StrictModel):
    email:str=Field(max_length=180)
    password:str=Field(min_length=1,max_length=200)
class ReportIn(StrictModel):
    rpe:int=Field(ge=0,le=10,strict=True)
    pain:int=Field(ge=0,le=10,strict=True)
    elapsed_seconds:int=Field(default=0,ge=0,le=86400)
    danger_signs:list[Literal['chest_pain','dizziness','fainting','unusual_breathlessness','acute_joint_pain']]=Field(default_factory=list,max_length=5)
class InterventionIn(StrictModel):
    note:str=Field(min_length=5,max_length=2000)
    outcome:Literal['contacted','referred','resolved','approve','reject']='contacted'
class AssessmentIn(StrictModel):
    phase:Literal['T0','T1']
    walk_m:float=Field(ge=0,le=3000,allow_inf_nan=False)
    goal_m:float|None=Field(default=None,gt=0,le=3000,allow_inf_nan=False)
    tug_seconds:float|None=Field(default=None,gt=0,le=600,allow_inf_nan=False)
    chair_reps:int|None=Field(default=None,ge=0,le=100)
    grip_kg:float|None=Field(default=None,ge=0,le=200,allow_inf_nan=False)
    standing_seconds:float|None=Field(default=None,ge=0,le=86400,allow_inf_nan=False)
    floor_rise:Literal['assisted','independent','not_tested']='not_tested'

class MobileAssessmentDraftIn(StrictModel):
    chair_reps:int|None=Field(default=None,ge=0,le=100)
    walk_m:float|None=Field(default=None,ge=0,le=3000,allow_inf_nan=False)
    standing_seconds:float|None=Field(default=None,ge=0,le=86400,allow_inf_nan=False)
    grip_kg:float|None=Field(default=None,ge=0,le=200,allow_inf_nan=False)
    tug_seconds:float|None=Field(default=None,gt=0,le=600,allow_inf_nan=False)
class UserIn(StrictModel):
    email:str=Field(pattern=r'^[^\s@]+@[^\s@]+\.[^\s@]+$',max_length=180)
    name:str=Field(min_length=2,max_length=100)
    password:str=Field(min_length=12,max_length=200)
class PilgrimIn(StrictModel):
    name:str=Field(min_length=2,max_length=100)
    age:int=Field(ge=55,le=100)
    city:str=Field(min_length=2,max_length=100)
    supervisor_id:int
class AssignmentIn(StrictModel):
    supervisor_id:int
class ProgramIn(StrictModel):
    program_id:int

class IntakeIn(StrictModel):
    objectives:str=Field(max_length=2000)
    mobility:str=Field(max_length=2000)
    health_declarations:str=Field(max_length=3000)
    source_note:str=Field(min_length=5,max_length=1000)

class PlanSessionIn(StrictModel):
    exercise_id:int
    scheduled_at:AwareDatetime
    target_seconds:int|None=Field(default=None,ge=1,le=86400)
    instructions:str=Field(default='',max_length=1000)

class PlanIn(StrictModel):
    pilgrim_id:int
    name:str=Field(min_length=2,max_length=150)
    objectives:str=Field(min_length=5,max_length=2000)
    weeks:int=Field(ge=1,le=52)
    schedule:list[PlanSessionIn]=Field(min_length=1,max_length=366)
    revision:int=Field(default=1,ge=1)
class CheckinIn(StrictModel):
    state:Literal['well','tired','help']
class MobileSessionRef(StrictModel):
    source: Literal['journey', 'legacy']
    id: int = Field(gt=0)

class DangerIn(StrictModel):
    signs: list[Literal['chest_pain','dizziness','fainting','unusual_breathlessness','acute_joint_pain']] = Field(default_factory=list, max_length=5)
    pain: int | None = Field(default=None, ge=0, le=10, strict=True)
    session: MobileSessionRef | None = None
class RuleDraftIn(StrictModel):
    version:str=Field(pattern=r'^\d+\.\d+\.\d+$',max_length=30)
    reference_note:str=Field(min_length=10,max_length=1000)
    parameters:dict[str,int]=Field(min_length=1,max_length=12)

class RegistrationIn(StrictModel):
    email:str=Field(pattern=r'^[^\s@]+@[^\s@]+\.[^\s@]+$',max_length=180)
    password:str=Field(min_length=12,max_length=200)
    name:str=Field(min_length=2,max_length=100)
    age:int=Field(ge=18,le=100)
    city:str=Field(min_length=2,max_length=100)
    consent:Literal[True]
    intake:IntakeIn
    @field_validator('intake')
    @classmethod
    def complete_questionnaire(cls,value):
        if any(not getattr(value,key).strip() for key in ('objectives','mobility','health_declarations')):
            raise ValueError('أكمل الاستبيان الصحي والبدني')
        return value
class CohortIn(StrictModel):
    name:str=Field(min_length=2,max_length=150)
    description:str=Field(min_length=5,max_length=2000)
    weeks:int=Field(ge=1,le=52)
    supervisor_ids:list[int]=Field(min_length=1,max_length=20)
    schedule:list[PlanSessionIn]=Field(default_factory=list,max_length=366)
    revision:int=Field(default=1,ge=1)
class CohortMemberIn(StrictModel):
    pilgrim_id:int
