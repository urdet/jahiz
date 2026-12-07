import os,secrets
from datetime import datetime,timedelta,timezone
import jwt
from fastapi import Depends,HTTPException
from fastapi.security import HTTPAuthorizationCredentials,HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.models import User
SECRET=os.getenv('JWT_SECRET') or secrets.token_urlsafe(48)
passwords=PasswordHash.recommended()
bearer=HTTPBearer(auto_error=False)
def token(subject,kind='staff'):
    now=datetime.now(timezone.utc)
    return jwt.encode({'sub':str(subject),'kind':kind,'iss':'jahiz','aud':'jahiz-clients','iat':now,'exp':now+timedelta(hours=2)},SECRET,algorithm='HS256')
def principal(auth:HTTPAuthorizationCredentials|None=Depends(bearer)):
    try:
        if not auth: raise ValueError()
        return jwt.decode(auth.credentials,SECRET,algorithms=['HS256'],audience='jahiz-clients',issuer='jahiz',options={'require':['exp','sub','kind','iat']})
    except (jwt.PyJWTError,ValueError):
        raise HTTPException(401,'Connexion requise ou expirée.')
def staff(p=Depends(principal),db:Session=Depends(get_db)):
    if p['kind']!='staff': raise HTTPException(403,'Accès encadrant requis.')
    user=db.get(User,int(p['sub']))
    if not user or not user.active: raise HTTPException(401,'Compte indisponible.')
    return user
def admin(user=Depends(staff)):
    if user.role!='ADMIN': raise HTTPException(403,'Accès administrateur requis.')
    return user


def can_create_exercises(user):
    return user.role == 'ADMIN' or (user.role == 'ENCADRANT' and user.clinical_authority)
