from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from backend.core.database import Base
def utcnow():
    return datetime.now(timezone.utc)
class User(Base):
    __tablename__='users'
    id:Mapped[int]=mapped_column(primary_key=True)
    email:Mapped[str]=mapped_column(String(180),unique=True)
    name:Mapped[str]=mapped_column(String(100))
    password_hash:Mapped[str]=mapped_column(String(255))
    role:Mapped[str]=mapped_column(String(20))
    active:Mapped[bool]=mapped_column(Boolean,default=True)
    clinical_authority:Mapped[bool]=mapped_column(Boolean,default=False)
class Pilgrim(Base):
    __tablename__='pilgrims'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(100))
    age:Mapped[int]=mapped_column(Integer)
    city:Mapped[str]=mapped_column(String(100))
    consent:Mapped[bool]=mapped_column(Boolean,default=False)
    suspended:Mapped[bool]=mapped_column(Boolean,default=False)
    program_id:Mapped[int|None]=mapped_column(ForeignKey('programs.id'))
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
    intake:Mapped[dict|None]=mapped_column(JSON,nullable=True)
class SupervisorAssignment(Base):
    __tablename__='supervisor_assignments'
    __table_args__=(UniqueConstraint('pilgrim_id'),)
    id:Mapped[int]=mapped_column(primary_key=True)
    pilgrim_id:Mapped[int]=mapped_column(ForeignKey('pilgrims.id'))
    supervisor_id:Mapped[int]=mapped_column(ForeignKey('users.id'))
class Assessment(Base):
    __tablename__='assessments'
    __table_args__=(UniqueConstraint('pilgrim_id','phase'),)
    id:Mapped[int]=mapped_column(primary_key=True)
    pilgrim_id:Mapped[int]=mapped_column(ForeignKey('pilgrims.id'))
    author_id:Mapped[int]=mapped_column(ForeignKey('users.id'))
    phase:Mapped[str]=mapped_column(String(2))
    results:Mapped[dict]=mapped_column(JSON)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
class Exercise(Base):
    __tablename__='exercises'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(150))
    name_ar:Mapped[str]=mapped_column(String(150))
    source:Mapped[str]=mapped_column(String(255))
    instructions:Mapped[str|None]=mapped_column(String(1000))
    status:Mapped[str]=mapped_column(String(50),default='PENDING_MEDICAL_VALIDATION')
class Program(Base):
    __tablename__='programs'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(150))
    exercise_ids:Mapped[list]=mapped_column(JSON)
    demo_only:Mapped[bool]=mapped_column(Boolean,default=True)
class Session(Base):
    __tablename__='sessions'
    id:Mapped[int]=mapped_column(primary_key=True)
    pilgrim_id:Mapped[int]=mapped_column(ForeignKey('pilgrims.id'))
    exercise_id:Mapped[int]=mapped_column(ForeignKey('exercises.id'))
    scheduled_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
    status:Mapped[str]=mapped_column(String(20),default='planned')
    target_seconds:Mapped[int|None]=mapped_column(Integer)
    instructions:Mapped[str|None]=mapped_column(String(1000),nullable=True)
class SessionReport(Base):
    __tablename__='session_reports'
    id:Mapped[int]=mapped_column(primary_key=True)
    session_id:Mapped[int]=mapped_column(ForeignKey('sessions.id'),unique=True)
    rpe:Mapped[int]=mapped_column(Integer)
    pain:Mapped[int]=mapped_column(Integer)
    elapsed_seconds:Mapped[int]=mapped_column(Integer,default=0)
    danger_signs:Mapped[list]=mapped_column(JSON,default=list)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
class Alert(Base):
    __tablename__='alerts'
    id:Mapped[int]=mapped_column(primary_key=True)
    pilgrim_id:Mapped[int]=mapped_column(ForeignKey('pilgrims.id'))
    rule:Mapped[str]=mapped_column(String(10))
    priority:Mapped[str]=mapped_column(String(20))
    reason:Mapped[str]=mapped_column(String(1000))
    action:Mapped[str]=mapped_column(String(50))
    status:Mapped[str]=mapped_column(String(20),default='open')
    ai:Mapped[dict]=mapped_column(JSON,default=dict)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
class Intervention(Base):
    __tablename__='interventions'
    id:Mapped[int]=mapped_column(primary_key=True)
    alert_id:Mapped[int]=mapped_column(ForeignKey('alerts.id'))
    author_id:Mapped[int]=mapped_column(ForeignKey('users.id'))
    note:Mapped[str]=mapped_column(String(2000))
    outcome:Mapped[str]=mapped_column(String(30))
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
class RuleExecution(Base):
    __tablename__='rule_executions'
    id:Mapped[int]=mapped_column(primary_key=True)
    pilgrim_id:Mapped[int]=mapped_column(ForeignKey('pilgrims.id'))
    version:Mapped[str]=mapped_column(String(30))
    inputs:Mapped[dict]=mapped_column(JSON)
    decisions:Mapped[list]=mapped_column(JSON)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
class AuditLog(Base):
    __tablename__='audit_logs'
    id:Mapped[int]=mapped_column(primary_key=True)
    actor_id:Mapped[int|None]=mapped_column(ForeignKey('users.id'))
    pilgrim_id:Mapped[int|None]=mapped_column(ForeignKey('pilgrims.id'))
    action:Mapped[str]=mapped_column(String(100))
    details:Mapped[dict]=mapped_column(JSON,default=dict)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
class RuleConfiguration(Base):
    __tablename__='rule_configurations'
    id:Mapped[int]=mapped_column(primary_key=True)
    version:Mapped[str]=mapped_column(String(30),unique=True)
    payload:Mapped[dict]=mapped_column(JSON)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
class DailyCheckin(Base):
    __tablename__='daily_checkins'
    id:Mapped[int]=mapped_column(primary_key=True)
    pilgrim_id:Mapped[int]=mapped_column(ForeignKey('pilgrims.id'))
    state:Mapped[str]=mapped_column(String(20))
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)

class ProgramPlan(Base):
    __tablename__='program_plans'
    id:Mapped[int]=mapped_column(primary_key=True)
    pilgrim_id:Mapped[int]=mapped_column(ForeignKey('pilgrims.id'))
    author_id:Mapped[int]=mapped_column(ForeignKey('users.id'))
    name:Mapped[str]=mapped_column(String(150))
    objectives:Mapped[str]=mapped_column(String(2000))
    weeks:Mapped[int]=mapped_column(Integer)
    schedule:Mapped[list]=mapped_column(JSON)
    status:Mapped[str]=mapped_column(String(20),default='draft')
    revision:Mapped[int]=mapped_column(Integer,default=1)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)

class PilgrimAccount(Base):
    __tablename__='pilgrim_accounts'
    id:Mapped[int]=mapped_column(primary_key=True)
    email:Mapped[str]=mapped_column(String(180),unique=True)
    password_hash:Mapped[str]=mapped_column(String(255))
    pilgrim_id:Mapped[int]=mapped_column(ForeignKey('pilgrims.id'),unique=True)
class Cohort(Base):
    __tablename__='cohorts'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(150))
    description:Mapped[str]=mapped_column(String(2000))
    weeks:Mapped[int]=mapped_column(Integer)
    schedule:Mapped[list]=mapped_column(JSON,default=list)
    revision:Mapped[int]=mapped_column(Integer,default=1)
class CohortSupervisor(Base):
    __tablename__='cohort_supervisors'
    __table_args__=(UniqueConstraint('cohort_id','supervisor_id'),)
    id:Mapped[int]=mapped_column(primary_key=True)
    cohort_id:Mapped[int]=mapped_column(ForeignKey('cohorts.id'))
    supervisor_id:Mapped[int]=mapped_column(ForeignKey('users.id'))
class CohortMember(Base):
    __tablename__='cohort_members'
    id:Mapped[int]=mapped_column(primary_key=True)
    cohort_id:Mapped[int]=mapped_column(ForeignKey('cohorts.id'))
    pilgrim_id:Mapped[int]=mapped_column(ForeignKey('pilgrims.id'),unique=True)

# Import additive models so Alembic and isolated test databases share one metadata.
from backend.models.platform import (LibraryItem, LibraryVersion, QuestionnaireResponse,
    AssessmentResult, CategoryDecision, IndividualProgram, JourneySession, SessionEvent,
    JourneyReport, WaitingEntry, PlatformSetting, AlertEvent, Message, Notification,
    NotificationDelivery, ExerciseVersionLink, ReminderDispatch)
