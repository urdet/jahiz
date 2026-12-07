import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api.routes import router
from backend.api import enrollment
from backend.api.downloads import router as downloads_router
from backend.api.platform import router as platform_router
from backend.api.media import router as media_router
app=FastAPI(title='JAHIZ · API de démonstration',version='0.1.0',description='Données fictives. Seuils indicatifs PENDING_MEDICAL_VALIDATION. Aucun diagnostic automatisé.')
app.add_middleware(CORSMiddleware,allow_origins=os.getenv('CORS_ORIGINS','http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080,http://127.0.0.1:8080').split(','),allow_credentials=False,allow_methods=['GET','POST','PATCH'],allow_headers=['Authorization','Content-Type','Idempotency-Key'])
app.include_router(router,prefix='/api')
app.include_router(downloads_router,prefix='/api')
app.include_router(platform_router,prefix='/api')
app.include_router(media_router,prefix='/api')
@app.get('/health')
def health(): return {'status':'ok','demo_only':True}
