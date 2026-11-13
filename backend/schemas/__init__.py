from typing import Literal
from pydantic import BaseModel,Field,ConfigDict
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
    standing_seconds:float|None=Field(default=None,ge=0,le=86400,allow_inf_nan=False)
    floor_rise:Literal['assisted','independent','not_tested']='not_tested'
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
class CheckinIn(StrictModel):
    state:Literal['well','tired','help']
class DangerIn(StrictModel):
    signs:list[Literal['chest_pain','dizziness','fainting','unusual_breathlessness','acute_joint_pain']]=Field(min_length=1,max_length=5)
class RuleDraftIn(StrictModel):
    version:str=Field(pattern=r'^\d+\.\d+\.\d+$',max_length=30)
    reference_note:str=Field(min_length=10,max_length=1000)
    parameters:dict[str,int]=Field(min_length=1,max_length=12)
