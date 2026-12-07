"""Additive preparation-platform records; library versions are immutable snapshots."""
from datetime import date, datetime
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from backend.core.database import Base
from backend.models import utcnow


class LibraryItem(Base):
    __tablename__ = 'library_items'
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(30), index=True)
    name: Mapped[str] = mapped_column(String(180))
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LibraryVersion(Base):
    __tablename__ = 'library_versions'
    __table_args__ = (UniqueConstraint('library_id', 'version'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    library_id: Mapped[int] = mapped_column(ForeignKey('library_items.id'), index=True)
    version: Mapped[int] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(String(180))
    definition: Mapped[dict] = mapped_column(JSON)
    validation_status: Mapped[str] = mapped_column(String(20), default='pending')
    approval_note: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    author_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class QuestionnaireResponse(Base):
    __tablename__ = 'questionnaire_responses'
    id: Mapped[int] = mapped_column(primary_key=True)
    pilgrim_id: Mapped[int] = mapped_column(ForeignKey('pilgrims.id'), index=True)
    questionnaire_version_id: Mapped[int] = mapped_column(ForeignKey('library_versions.id'))
    answers: Mapped[dict] = mapped_column(JSON)
    definition_snapshot: Mapped[dict] = mapped_column(JSON)
    author_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ExerciseVersionLink(Base):
    __tablename__ = 'exercise_version_links'
    version_id: Mapped[int] = mapped_column(ForeignKey('library_versions.id'), primary_key=True)
    exercise_id: Mapped[int] = mapped_column(ForeignKey('exercises.id'), unique=True)


class AssessmentResult(Base):
    __tablename__ = 'assessment_results'
    __table_args__ = (UniqueConstraint('pilgrim_id', 'phase', 'cycle'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    pilgrim_id: Mapped[int] = mapped_column(ForeignKey('pilgrims.id'), index=True)
    assessment_version_id: Mapped[int] = mapped_column(ForeignKey('library_versions.id'))
    phase: Mapped[str] = mapped_column(String(10))
    cycle: Mapped[int] = mapped_column(Integer)
    results: Mapped[dict] = mapped_column(JSON)
    definition_snapshot: Mapped[dict] = mapped_column(JSON)
    observations: Mapped[str] = mapped_column(String(4000), default='')
    author_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CategoryDecision(Base):
    __tablename__ = 'category_decisions'
    id: Mapped[int] = mapped_column(primary_key=True)
    pilgrim_id: Mapped[int] = mapped_column(ForeignKey('pilgrims.id'), index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey('library_items.id'))
    category_version_id: Mapped[int] = mapped_column(ForeignKey('library_versions.id'))
    reasons: Mapped[list] = mapped_column(JSON)
    note: Mapped[str] = mapped_column(String(2000))
    author_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class IndividualProgram(Base):
    __tablename__ = 'individual_programs'
    id: Mapped[int] = mapped_column(primary_key=True)
    pilgrim_id: Mapped[int] = mapped_column(ForeignKey('pilgrims.id'), index=True)
    template_version_id: Mapped[int | None] = mapped_column(ForeignKey('library_versions.id'), nullable=True)
    name: Mapped[str] = mapped_column(String(180))
    definition: Mapped[dict] = mapped_column(JSON)
    start_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default='draft')
    revision: Mapped[int] = mapped_column(Integer, default=1)
    observations: Mapped[str] = mapped_column(String(4000), default='')
    author_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class JourneySession(Base):
    __tablename__ = 'journey_sessions'
    __table_args__ = (UniqueConstraint('program_id', 'day', 'session_key'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    program_id: Mapped[int] = mapped_column(ForeignKey('individual_programs.id'), index=True)
    pilgrim_id: Mapped[int] = mapped_column(ForeignKey('pilgrims.id'), index=True)
    day: Mapped[int] = mapped_column(Integer)
    session_key: Mapped[str] = mapped_column(String(80))
    name: Mapped[str] = mapped_column(String(180))
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    schedule_timezone: Mapped[str | None] = mapped_column(String(100), nullable=True)
    prescription: Mapped[list] = mapped_column(JSON)
    legacy_session_ids: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(20), default='planned')


class SessionEvent(Base):
    __tablename__ = 'session_events'
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey('journey_sessions.id'), index=True)
    type: Mapped[str] = mapped_column(String(20))
    seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reason: Mapped[str] = mapped_column(String(2000), default='')
    author_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class JourneyReport(Base):
    __tablename__ = 'journey_reports'
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey('journey_sessions.id'), unique=True)
    condition: Mapped[str] = mapped_column(String(10))
    rpe: Mapped[int] = mapped_column(Integer)
    pain: Mapped[int] = mapped_column(Integer)
    elapsed_seconds: Mapped[int] = mapped_column(Integer)
    interrupted: Mapped[bool] = mapped_column(Boolean, default=False)
    interruption_reason: Mapped[str] = mapped_column(String(2000), default='')
    danger_signs: Mapped[list] = mapped_column(JSON, default=list)
    measurements: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class WaitingEntry(Base):
    __tablename__ = 'waiting_entries'
    id: Mapped[int] = mapped_column(primary_key=True)
    pilgrim_id: Mapped[int] = mapped_column(ForeignKey('pilgrims.id'), unique=True)
    queued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PlatformSetting(Base):
    __tablename__ = 'platform_settings'
    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AlertEvent(Base):
    __tablename__ = 'alert_events'
    id: Mapped[int] = mapped_column(primary_key=True)
    alert_id: Mapped[int] = mapped_column(ForeignKey('alerts.id'), index=True)
    action: Mapped[str] = mapped_column(String(30))
    note: Mapped[str] = mapped_column(String(2000))
    author_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Message(Base):
    __tablename__ = 'messages'
    id: Mapped[int] = mapped_column(primary_key=True)
    pilgrim_id: Mapped[int] = mapped_column(ForeignKey('pilgrims.id'), index=True)
    sender_kind: Mapped[str] = mapped_column(String(10))
    sender_id: Mapped[int] = mapped_column(Integer)
    body: Mapped[str] = mapped_column(String(4000))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Notification(Base):
    __tablename__ = 'notifications'
    id: Mapped[int] = mapped_column(primary_key=True)
    recipient_kind: Mapped[str] = mapped_column(String(10), index=True)
    recipient_id: Mapped[int] = mapped_column(Integer, index=True)
    event: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(String(2000))
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    delivery_status: Mapped[str] = mapped_column(String(20), default='available')
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class NotificationDelivery(Base):
    __tablename__ = 'notification_deliveries'
    id: Mapped[int] = mapped_column(primary_key=True)
    notification_id: Mapped[int] = mapped_column(ForeignKey('notifications.id'), index=True)
    channel: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20))
    error: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    attempted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MobileReceipt(Base):
    __tablename__ = 'mobile_receipts'
    __table_args__ = (UniqueConstraint('pilgrim_id', 'operation', 'key'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    pilgrim_id: Mapped[int] = mapped_column(ForeignKey('pilgrims.id'))
    operation: Mapped[str] = mapped_column(String(180))
    key: Mapped[str] = mapped_column(String(120))
    fingerprint: Mapped[str] = mapped_column(String(64))
    result: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ReminderDispatch(Base):
    """One durable due-session notification event, across scheduler workers."""
    __tablename__ = 'reminder_dispatches'
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey('journey_sessions.id'), unique=True)
    local_date: Mapped[date] = mapped_column(Date)
    timezone: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
