from backend.core.database import flush
"""Validation and immutable version creation for the managed content library."""
import copy
import math
from datetime import date
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select
from backend.models import LibraryItem, LibraryVersion
from backend.schemas.platform import (ExerciseDefinition, QuestionnaireDefinition,
    AssessmentDefinition, CategoryDefinition, TemplateDefinition)

KINDS = {'exercises': ExerciseDefinition, 'questionnaires': QuestionnaireDefinition,
         'assessments': AssessmentDefinition, 'categories': CategoryDefinition,
         'templates': TemplateDefinition}
CLINICAL_KINDS = {'exercises', 'assessments', 'categories'}


def require_kind(kind):
    if kind not in KINDS:
        raise HTTPException(404, 'Unknown library kind')


def latest(db, item):
    return db.scalar(select(LibraryVersion).where(LibraryVersion.library_id == item.id)
                     .order_by(LibraryVersion.version.desc()).limit(1))


def version(db, vid, kind, *, usable=False):
    row = db.get(LibraryVersion, vid)
    item = db.get(LibraryItem, row.library_id) if row else None
    if not row or not item or item.kind != kind:
        raise HTTPException(422, f'Unknown {kind} version: {vid}')
    if usable and (item.archived or not row.definition.get('active', True)):
        raise HTTPException(409, 'Content is archived or inactive')
    return row


def distinct(values, label):
    if len(values) != len(set(values)):
        raise HTTPException(422, f'Duplicate {label}')


def validate_definition(db, kind, definition):
    require_kind(kind)
    try:
        data = KINDS[kind].model_validate(definition).model_dump(mode='json')
    except ValidationError as exc:
        raise HTTPException(422, exc.errors(include_context=False))
    if kind == 'exercises':
        distinct([m['key'] for m in data['measurements']], 'measurement key')
        for m in data['measurements']:
            if m['mode'] == 'fixed':
                validate_value(m, m['value'])
    elif kind == 'questionnaires':
        distinct([q['key'] for q in data['questions']], 'question key')
    elif kind == 'assessments':
        distinct([i['key'] for i in data['items']], 'assessment item key')
        for item in data['items']:
            version(db, item['exercise_version_id'], 'exercises', usable=True)
            distinct([m['key'] for m in item['measurements']], 'measurement key')
    elif kind == 'templates':
        for day in data['days']:
            for session in day['sessions']:
                for prescription in session['exercises']:
                    ex = version(db, prescription['exercise_version_id'], 'exercises', usable=True)
                    validate_parameters(ex.definition['measurements'], prescription['parameters'])
    elif kind == 'categories' and data['default_template_id'] is not None:
        template = db.get(LibraryItem, data['default_template_id'])
        if not template or template.kind != 'templates' or template.archived:
            raise HTTPException(422, 'Default program must reference an available template')
    return data


def validate_value(field, value):
    typ = field['type']
    if typ in ('timer', 'repetitions', 'number'):
        if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
            raise HTTPException(422, f"{field['key']}: a finite number is required")
        if typ in ('timer', 'repetitions') and (value < 0 or (typ == 'repetitions' and int(value) != value)):
            raise HTTPException(422, f"{field['key']}: invalid duration or count")
        if field.get('min') is not None and value < field['min']:
            raise HTTPException(422, f"{field['key']}: below configured minimum")
        if field.get('max') is not None and value > field['max']:
            raise HTTPException(422, f"{field['key']}: above configured maximum")
    elif typ == 'boolean' and not isinstance(value, bool):
        raise HTTPException(422, f"{field['key']}: a boolean is required")
    elif typ == 'text' and (not isinstance(value, str) or len(value) > 4000):
        raise HTTPException(422, f"{field['key']}: text up to 4000 characters is required")


def validate_parameters(measurements, parameters, *, results=False):
    fields = {f['key']: f for f in measurements}
    if set(parameters) - fields.keys():
        raise HTTPException(422, 'Unknown measurement keys')
    for key, field in fields.items():
        if key not in parameters:
            if results and field.get('required') and field.get('mode') != 'fixed':
                raise HTTPException(422, f'{key}: required result missing')
            continue
        validate_value(field, parameters[key])
        if not results and field.get('mode') == 'fixed' and parameters[key] != field['value']:
            raise HTTPException(422, f'{key}: fixed library value cannot be replaced')


def validate_answers(definition, answers):
    fields = {q['key']: q for q in definition['questions'] if q['active']}
    if set(answers) - fields.keys():
        raise HTTPException(422, 'Unknown or inactive questionnaire questions')
    for key, question in fields.items():
        value = answers.get(key)
        missing = value is None or value == '' or value == []
        if missing:
            if question['required']:
                raise HTTPException(422, f'{key}: required answer missing')
            continue
        typ = question['type']
        if typ == 'number':
            validate_value({**question, 'type': 'number'}, value)
        elif typ == 'boolean':
            if not isinstance(value, bool):
                raise HTTPException(422, f'{key}: a boolean is required')
        elif typ == 'single_choice':
            if value not in question['options']:
                raise HTTPException(422, f'{key}: select a configured choice')
        elif typ == 'multiple_choice':
            if not isinstance(value, list) or any(not isinstance(v, str) or v not in question['options'] for v in value) or len(set(value)) != len(value):
                raise HTTPException(422, f'{key}: select distinct configured choices')
        elif typ == 'date':
            try:
                if not isinstance(value, str):
                    raise ValueError()
                date.fromisoformat(value)
            except ValueError:
                raise HTTPException(422, f'{key}: use YYYY-MM-DD')
        elif not isinstance(value, str) or len(value) > 4000:
            raise HTTPException(422, f'{key}: text up to 4000 characters required')
        if typ == 'text' and ((question['min'] is not None and len(value) < question['min']) or (question['max'] is not None and len(value) > question['max'])):
            raise HTTPException(422, f'{key}: text length outside configured bounds')


def item_record(db, item):
    v = latest(db, item)
    return {'id': item.id, 'kind': item.kind, 'name': item.name, 'archived': item.archived,
            'revision': item.revision, 'current_version': v.version,
            'current_version_id': v.id, 'definition': v.definition,
            'validation_status': v.validation_status, 'created_at': item.created_at}


def add_version(db, item, author, definition, status='pending', note=None):
    if status == 'approved' and item.kind == 'assessments':
        for entry in definition['items']:
            if version(db, entry['exercise_version_id'], 'exercises', usable=True).validation_status != 'approved':
                raise HTTPException(409, 'Assessment exercises require professional approval')
    previous = latest(db, item)
    row = LibraryVersion(library_id=item.id, version=previous.version + 1 if previous else 1,
                         name=item.name, definition=copy.deepcopy(definition),
                         validation_status=status, approval_note=note, author_id=author)
    db.add(row)
    flush(db)
    return row
