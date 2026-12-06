import os
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.exc import IntegrityError, OperationalError
from fastapi import HTTPException
DATABASE_URL=os.getenv('DATABASE_URL','sqlite:///./jahiz.db')
engine=create_engine(DATABASE_URL,connect_args={'check_same_thread':False} if DATABASE_URL.startswith('sqlite') else {})
if DATABASE_URL.startswith('sqlite'):
    @event.listens_for(engine,'connect')
    def foreign_keys(conn,_):
        conn.execute('PRAGMA foreign_keys=ON')
SessionLocal=sessionmaker(bind=engine,expire_on_commit=False)
class Base(DeclarativeBase):
    pass

def flush(db):
    """Translate conflicts at the point they occur, including explicit flushes."""
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'A conflicting record already exists. Reload and try again.')
    except OperationalError as exc:
        db.rollback()
        if 'locked' in str(exc).lower() or 'deadlock' in str(exc).lower():
            raise HTTPException(409, 'Concurrent update; reload and retry.')
        raise
def get_db():
    with SessionLocal() as db:
        try:
            yield db
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, 'A conflicting record already exists. Reload and try again.')
        except OperationalError as exc:
            db.rollback()
            if 'locked' in str(exc).lower() or 'deadlock' in str(exc).lower():
                raise HTTPException(409, 'Concurrent update; reload and retry.')
            raise
