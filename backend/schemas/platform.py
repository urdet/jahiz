"""Explicit input contracts for versioned content and preparation workflows."""
from datetime import date, time
from typing import Any, Literal
from pydantic import Field, field_validator, model_validator
from backend.schemas import StrictModel, ReportIn


class Measurement(StrictModel):
    key: str = Field(pattern=r'^[A-Za-z][A-Za-z0-9_]{0,79}$')
    label: str = Field(min_length=1, max_length=180)
    type: Literal['timer', 'repetitions', 'number', 'text', 'boolean']
    unit: str = Field(default='', max_length=30)
    required: bool = False
    mode: Literal['fixed', 'entered'] = 'entered'
    value: float | str | bool | None = None
    min: float | None = Field(default=None, allow_inf_nan=False)
    max: float | None = Field(default=None, allow_inf_nan=False)

    @model_validator(mode='after')
    def coherent(self):
        if self.min is not None and self.max is not None and self.min > self.max:
            raise ValueError('Measurement minimum exceeds maximum')
        if self.mode == 'fixed' and self.value is None:
            raise ValueError('Fixed measurements require a value')
        return self


class Media(StrictModel):
    type: Literal['video', 'gif', 'image', 'slides']
    url: str = Field(default='', max_length=2000)
    urls: list[str] = Field(default_factory=list, max_length=30)
    caption: str = Field(default='', max_length=500)

    @model_validator(mode='after')
    def safe_urls(self):
        values = self.urls if self.type == 'slides' else [self.url]
        if not values or any(not (v.startswith('https://') or (v.startswith('/') and not v.startswith('//'))) for v in values):
            raise ValueError('Use HTTPS media URLs or application-relative paths')
        return self


class ExerciseDefinition(StrictModel):
    description: str = Field(default='', max_length=4000)
    instructions: str = Field(default='', max_length=8000)
    category: str = Field(default='', max_length=180)
    purpose: str = Field(default='', max_length=2000)
    safety_instructions: str = Field(default='', max_length=4000)
    media: list[Media] = Field(default_factory=list, max_length=30)
    measurements: list[Measurement] = Field(default_factory=list, max_length=30)
    active: bool = True


class Question(StrictModel):
    key: str = Field(pattern=r'^[A-Za-z][A-Za-z0-9_]{0,79}$')
    label: str = Field(min_length=1, max_length=500)
    type: Literal['text', 'number', 'boolean', 'single_choice', 'multiple_choice', 'date']
    required: bool = False
    active: bool = True
    options: list[str] = Field(default_factory=list, max_length=100)
    min: float | None = Field(default=None, allow_inf_nan=False)
    max: float | None = Field(default=None, allow_inf_nan=False)

    @model_validator(mode='after')
    def coherent(self):
        if self.type in ('single_choice', 'multiple_choice') and (not self.options or len(set(self.options)) != len(self.options)):
            raise ValueError('Choices require distinct options')
        if self.min is not None and self.max is not None and self.min > self.max:
            raise ValueError('Question minimum exceeds maximum')
        return self


class QuestionnaireDefinition(StrictModel):
    questions: list[Question] = Field(min_length=1, max_length=150)
    active: bool = True


class AssessmentItem(StrictModel):
    key: str = Field(pattern=r'^[A-Za-z][A-Za-z0-9_]{0,79}$')
    exercise_version_id: int = Field(gt=0)
    instructions: str = Field(default='', max_length=4000)
    rest_seconds: int = Field(default=0, ge=0, le=86400)
    parameters: dict[str, float | str | bool] = Field(default_factory=dict, max_length=30)
    measurements: list[Measurement] = Field(min_length=1, max_length=30)


class AssessmentDefinition(StrictModel):
    phase: Literal['initial', 'final']
    items: list[AssessmentItem] = Field(min_length=1, max_length=50)
    active: bool = True


class Criterion(StrictModel):
    source: Literal['questionnaire', 'assessment']
    key: str = Field(min_length=1, max_length=180)
    op: Literal['eq', 'ne', 'gt', 'gte', 'lt', 'lte', 'contains']
    value: float | str | bool | list[str]
    explanation: str = Field(min_length=1, max_length=1000)

    @field_validator('value')
    @classmethod
    def finite_number(cls, value):
        import math
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError('Rule values must be finite')
        return value


class CategoryDefinition(StrictModel):
    description: str = Field(default='', max_length=4000)
    criteria: list[Criterion] = Field(default_factory=list, max_length=50)
    default_template_id: int | None = Field(default=None, gt=0)
    active: bool = True


class Prescription(StrictModel):
    exercise_version_id: int = Field(gt=0)
    parameters: dict[str, float | str | bool] = Field(default_factory=dict, max_length=30)
    rest_seconds: int = Field(default=0, ge=0, le=86400)
    instructions: str = Field(default='', max_length=4000)


class DailySession(StrictModel):
    key: str = Field(pattern=r'^[A-Za-z][A-Za-z0-9_]{0,79}$')
    name: str = Field(min_length=1, max_length=180)
    time: str = Field(default='09:00', pattern=r'^([01]\d|2[0-3]):[0-5]\d$')
    exercises: list[Prescription] = Field(min_length=1, max_length=30)


class ProgramDay(StrictModel):
    day: int = Field(ge=1, le=14)
    sessions: list[DailySession] = Field(default_factory=list, max_length=10)


class TemplateDefinition(StrictModel):
    days: list[ProgramDay] = Field(min_length=14, max_length=14)
    active: bool = True

    @model_validator(mode='after')
    def all_days(self):
        if sorted(day.day for day in self.days) != list(range(1, 15)):
            raise ValueError('Programs require each day 1–14 exactly once; rest days may be empty')
        if not any(day.sessions for day in self.days):
            raise ValueError('At least one session is required')
        for day in self.days:
            if len({s.key for s in day.sessions}) != len(day.sessions):
                raise ValueError('Session keys must be distinct within a day')
        return self


class LibraryCreate(StrictModel):
    name: str = Field(min_length=2, max_length=180)
    definition: dict
    validation_status: Literal['pending', 'approved'] = 'pending'


class LibraryUpdate(StrictModel):
    revision: int = Field(ge=1)
    name: str | None = Field(default=None, min_length=2, max_length=180)
    definition: dict | None = None
    archived: bool | None = None
    validation_status: Literal['pending', 'approved'] | None = None


class Named(StrictModel):
    name: str = Field(min_length=2, max_length=180)


class Note(StrictModel):
    note: str = Field(min_length=5, max_length=2000)


class Assignment(StrictModel):
    pilgrim_id: int = Field(gt=0)
    supervisor_id: int | None = Field(default=None, gt=0)


class SupervisorCreate(StrictModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(pattern=r'^[^\s@]+@[^\s@]+\.[^\s@]+$', max_length=180)
    password: str = Field(min_length=12, max_length=200)
    clinical_authority: bool = False


class SupervisorUpdate(StrictModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    email: str | None = Field(default=None, pattern=r'^[^\s@]+@[^\s@]+\.[^\s@]+$', max_length=180)
    active: bool | None = None
    clinical_authority: bool | None = None
    password: str | None = Field(default=None, min_length=12, max_length=200)


class QuestionnaireSubmit(StrictModel):
    questionnaire_version_id: int = Field(gt=0)
    answers: dict[str, Any] = Field(max_length=150)


class AssessmentSubmit(StrictModel):
    assessment_version_id: int = Field(gt=0)
    phase: Literal['initial', 'final']
    cycle: int = Field(default=1, ge=1, le=100)
    results: dict[str, dict[str, Any]] = Field(max_length=50)
    observations: str = Field(default='', max_length=4000)


class CategorySelect(Note):
    category_id: int = Field(gt=0)


class ProgramCreate(StrictModel):
    template_version_id: int | None = Field(default=None, gt=0)
    name: str = Field(min_length=2, max_length=180)
    start_date: date
    definition: dict | None = None


class ProgramUpdate(StrictModel):
    revision: int = Field(ge=1)
    name: str | None = Field(default=None, min_length=2, max_length=180)
    start_date: date | None = None
    definition: dict | None = None


class Complete(StrictModel):
    observations: str = Field(default='', max_length=4000)


class EventIn(StrictModel):
    type: Literal['pause', 'resume', 'rest', 'interrupt']
    seconds: int | None = Field(default=None, ge=0, le=86400)
    reason: str = Field(default='', max_length=2000)


class JourneyReportIn(ReportIn):
    condition: Literal['bad', 'good', 'great']
    interrupted: bool = False
    interruption_reason: str = Field(default='', max_length=2000)
    measurements: dict[str, dict[str, Any]] = Field(default_factory=dict, max_length=30)


class AlertAction(Note):
    action: Literal['acknowledge', 'escalate', 'resolve']


class MessageIn(StrictModel):
    pilgrim_id: int = Field(gt=0)
    body: str = Field(min_length=1, max_length=4000)


class MobileMessageIn(StrictModel):
    body: str = Field(min_length=1, max_length=4000)


class SettingsIn(StrictModel):
    settings: dict[str, Any] = Field(max_length=12)
