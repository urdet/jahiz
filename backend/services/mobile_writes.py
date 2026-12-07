"""Commit each mobile operation and its optional replay receipt together."""
from functools import wraps
from hashlib import sha256
import json

from fastapi import HTTPException, Header
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select, update
from backend.models import Pilgrim
from backend.models.platform import MobileReceipt


def receipt_key(value: str | None = Header(None, alias='Idempotency-Key', min_length=1, max_length=120)):
    return value


def mobile_write(fn):
    @wraps(fn)
    def transaction(**args):
        db, pid, principal = args['db'], args['pid'], args['p']
        if principal.get('kind') != 'pilgrim' or int(principal['sub']) != pid:
            raise HTTPException(403, 'Mobile access restricted to your dossier')
        # Acquire the writer lock before reading the receipt, consent, or session.
        try:
            if db.get_bind().dialect.name == 'sqlite':
                db.execute(update(Pilgrim).where(Pilgrim.id == pid).values(suspended=Pilgrim.suspended))
            person = db.scalar(select(Pilgrim).where(Pilgrim.id == pid).with_for_update().execution_options(populate_existing=True))
            if person is None:
                raise HTTPException(404, 'Pilgrim not found')
            if fn.__name__ != 'consent' and not person.consent:
                raise HTTPException(409, 'Consent is required')
            key = args['key']
            if key:
                operation = ':'.join([fn.__name__] + [str(args[k]) for k in ('sid', 'nid') if k in args])
                body = args.get('body')
                fingerprint = sha256(json.dumps(body.model_dump(mode='json') if body else {}, sort_keys=True,
                                                 separators=(',', ':')).encode()).hexdigest()
                previous = db.scalar(select(MobileReceipt).where(MobileReceipt.pilgrim_id == pid,
                    MobileReceipt.operation == operation, MobileReceipt.key == key))
                if previous:
                    if previous.fingerprint != fingerprint:
                        raise HTTPException(409, 'This submission key was used with different data')
                    result = previous.result
                    db.commit()
                    return result
            result = jsonable_encoder(fn(**args))
            if key:
                result['receipt'] = {'key': key, 'status': 'committed'}
                db.add(MobileReceipt(pilgrim_id=pid, operation=operation, key=key,
                                     fingerprint=fingerprint, result=result))
            db.commit()
            return result
        except Exception:
            db.rollback()
            raise
    return transaction
