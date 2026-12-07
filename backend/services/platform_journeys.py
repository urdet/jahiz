from backend.core.database import flush
"""Personal copies, compatible comparisons and source-preserving session generation."""
import copy
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from fastapi import HTTPException
from sqlalchemy import select
from backend.models import (AssessmentResult, LibraryItem, LibraryVersion, QuestionnaireResponse,
    IndividualProgram, JourneySession, ExerciseVersionLink, Exercise, Session)
from backend.services.platform_content import version, validate_definition, latest
from backend.services.platform_notifications import settings


def compare(db, pid, cycle=1):
    rows = {r.phase: r for r in db.scalars(select(AssessmentResult).where(AssessmentResult.pilgrim_id == pid, AssessmentResult.cycle == cycle))}
    initial, final = rows.get('initial'), rows.get('final')
    comparable, incompatible = [], []
    def flatten(row):
        values = {}
        if not row:
            return values
        for item in row.definition_snapshot['items']:
            for measure in item['measurements']:
                key = f"{item['key']}.{measure['key']}"
                result = row.results.get(item['key'], {}).get(measure['key'])
                values[key] = (item, measure, result)
        return values
    left, right = flatten(initial), flatten(final)
    for key in sorted(left.keys() | right.keys()):
        if key not in left or key not in right:
            incompatible.append({'key': key, 'label': (left.get(key) or right[key])[1]['label'], 'reason_code': 'absent', 'reason': 'Measurement is absent from one assessment'})
            continue
        a, b = left[key], right[key]
        if a[0]['exercise_version_id'] != b[0]['exercise_version_id'] or a[0]['parameters'] != b[0]['parameters'] or any(a[1].get(k) != b[1].get(k) for k in ('type', 'unit', 'mode')):
            incompatible.append({'key': key, 'label': (left.get(key) or right[key])[1]['label'], 'reason_code': 'protocol', 'reason': 'Exercise version, protocol, measurement type or unit differs'})
        elif a[2] is None or b[2] is None:
            incompatible.append({'key': key, 'label': (left.get(key) or right[key])[1]['label'], 'reason_code': 'missing', 'reason': 'A recorded measurement is missing'})
        elif a[1]['type'] not in ('timer', 'repetitions', 'number'):
            incompatible.append({'key': key, 'label': (left.get(key) or right[key])[1]['label'], 'reason_code': 'non_numeric', 'reason': 'Non-numeric measurement: review the recorded values directly', 'initial': a[2], 'final': b[2]})
        else:
            comparable.append({'key': key, 'label': a[1]['label'], 'unit': a[1]['unit'],
                               'initial': a[2], 'final': b[2], 'change': b[2] - a[2]})
    return {'cycle': cycle, 'initial_id': initial.id if initial else None,
            'final_id': final.id if final else None, 'comparable': comparable, 'incompatible': incompatible}


def suggestions(db, pid):
    questionnaire_values = {}
    for response in db.scalars(select(QuestionnaireResponse).where(QuestionnaireResponse.pilgrim_id == pid).order_by(QuestionnaireResponse.id)):
        questionnaire_values.update(response.answers)
    assessment_values = {}
    for assessment in db.scalars(select(AssessmentResult).where(AssessmentResult.pilgrim_id == pid).order_by(AssessmentResult.cycle, AssessmentResult.id)):
        for key, results in assessment.results.items():
            for measure, value in results.items():
                assessment_values[f'{key}.{measure}'] = value
    items = []
    for category in db.scalars(select(LibraryItem).where(LibraryItem.kind == 'categories', LibraryItem.archived == False)):
        v = latest(db, category)
        approved = v.validation_status == 'approved' and v.definition.get('active', True)
        reasons, matches = [], []
        for rule in v.definition['criteria']:
            value = (questionnaire_values if rule['source'] == 'questionnaire' else assessment_values).get(rule['key'])
            matched = False
            if approved and value is not None:
                target = rule['value']
                try:
                    op = rule['op']
                    compatible = (type(value) is type(target) or
                                  (isinstance(value, (int, float)) and not isinstance(value, bool) and isinstance(target, (int, float)) and not isinstance(target, bool)))
                    if op == 'eq': matched = compatible and value == target
                    elif op == 'ne': matched = compatible and value != target
                    elif op == 'contains': matched = target in value
                    elif isinstance(value, (int, float)) and not isinstance(value, bool) and isinstance(target, (int, float)) and not isinstance(target, bool):
                        matched = {'gt': value > target, 'gte': value >= target, 'lt': value < target, 'lte': value <= target}.get(op, False)
                except TypeError:
                    matched = False
            matches.append(matched)
            reasons.append({'key': rule['key'], 'source': rule['source'], 'matched': matched,
                            'value': value if approved else None,
                            'explanation': rule['explanation'] if approved else 'Rule pending professional approval; not evaluated'})
        items.append({'category_id': category.id, 'category_version_id': v.id, 'name': v.name,
                      'matched': approved and bool(matches) and all(matches), 'approved': approved,
                      'reasons': reasons, 'default_template_id': v.definition.get('default_template_id')})
    return {'items': items, 'requires_supervisor_decision': True}


def legacy_exercise(db, exercise_version):
    link = db.get(ExerciseVersionLink, exercise_version.id)
    if link:
        return link.exercise_id
    # Serialize creation of the immutable version -> legacy exercise bridge.
    db.scalar(select(LibraryItem).where(LibraryItem.id == exercise_version.library_id).with_for_update())
    link = db.get(ExerciseVersionLink, exercise_version.id)
    if link:
        return link.exercise_id
    ex = Exercise(name=exercise_version.name[:150], name_ar=exercise_version.name[:150],
                  source=f'platform-version:{exercise_version.id}',
                  instructions=exercise_version.definition.get('instructions', '')[:1000], status='VALIDATED')
    db.add(ex)
    flush(db)
    db.add(ExerciseVersionLink(version_id=exercise_version.id, exercise_id=ex.id))
    flush(db)
    return ex.id


def resolve_program_approvals(db, definition):
    """Resolve draft references only when an approved snapshot matches the prescription."""
    resolved = copy.deepcopy(definition)
    replacements = {}
    for day in resolved['days']:
        for session in day['sessions']:
            for prescription in session['exercises']:
                original_id = prescription['exercise_version_id']
                if original_id in replacements:
                    prescription['exercise_version_id'] = replacements[original_id]
                    continue
                original = version(db, original_id, 'exercises', usable=True)
                if original.validation_status == 'approved':
                    continue
                original_definition = json.dumps(original.definition, sort_keys=True)
                approved = next((candidate for candidate in db.scalars(
                    select(LibraryVersion).where(
                        LibraryVersion.library_id == original.library_id,
                        LibraryVersion.version > original.version,
                        LibraryVersion.validation_status == 'approved',
                    ).order_by(LibraryVersion.version.desc())
                ) if candidate.name == original.name and json.dumps(candidate.definition, sort_keys=True) == original_definition), None)
                if approved is None:
                    raise HTTPException(409,
                        f"اليوم {day['day']}، حصة «{session['name']}»: الإصدار {original.version} "
                        f"من تمرين «{original.name}» غير معتمد. اختر الإصدار المعتمد "
                        "وراجع إعدادات التمرين قبل إعادة التفعيل.")
                replacements[original_id] = approved.id
                prescription['exercise_version_id'] = approved.id
    return resolved, replacements


def generate_sessions(db, program):
    zone = ZoneInfo(settings(db)['timezone'])
    for day in program.definition['days']:
        for session in day['sessions']:
            when = datetime.fromisoformat(f"{program.start_date + timedelta(days=day['day'] - 1)}T{session['time']}:00").replace(tzinfo=zone)
            prescriptions, legacy_ids = [], []
            for index, prescription in enumerate(session['exercises']):
                ex = version(db, prescription['exercise_version_id'], 'exercises', usable=True)
                if ex.validation_status != 'approved':
                    raise HTTPException(409, 'Every prescribed exercise requires professional approval')
                snapshot = {**copy.deepcopy(prescription), 'key': str(index), 'name': ex.name,
                            'exercise_definition': copy.deepcopy(ex.definition)}
                prescriptions.append(snapshot)
                seconds = None
                for measurement in ex.definition['measurements']:
                    if measurement['type'] == 'timer':
                        candidate = prescription['parameters'].get(measurement['key'], measurement.get('value'))
                        if candidate is not None:
                            seconds = int(candidate)
                        break
                old = Session(pilgrim_id=program.pilgrim_id, exercise_id=legacy_exercise(db, ex),
                              scheduled_at=when, target_seconds=seconds,
                              instructions=prescription['instructions'][:1000] or None)
                db.add(old)
                flush(db)
                legacy_ids.append(old.id)
            db.add(JourneySession(program_id=program.id, pilgrim_id=program.pilgrim_id,
                   day=day['day'], session_key=session['key'], name=session['name'],
                   scheduled_at=when, schedule_timezone=zone.key,
                   prescription=prescriptions, legacy_session_ids=legacy_ids))
