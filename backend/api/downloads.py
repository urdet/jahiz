import os
from pathlib import Path
from fastapi import APIRouter,HTTPException
from fastapi.responses import FileResponse

router=APIRouter()

@router.get('/downloads/android',tags=['Downloads'])
def download_android():
    default=Path(__file__).resolve().parents[2]/'mobile/build/app/outputs/flutter-apk/app-debug.apk'
    apk=Path(os.getenv('JAHIZ_APK_PATH',str(default)))
    if not apk.is_file():
        raise HTTPException(404,'نسخة Android غير متاحة حالياً. يرجى المحاولة لاحقاً.')
    return FileResponse(apk,media_type='application/vnd.android.package-archive',filename='JAHIZ-Android.apk',headers={'Cache-Control':'no-cache','X-Content-Type-Options':'nosniff'})
