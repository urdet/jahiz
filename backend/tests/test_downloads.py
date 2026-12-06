from fastapi.testclient import TestClient
from backend.main import app

def test_public_apk_download_and_range(tmp_path,monkeypatch):
    apk=tmp_path/'app.apk';apk.write_bytes(b'PK\x03\x04demo')
    monkeypatch.setenv('JAHIZ_APK_PATH',str(apk))
    with TestClient(app) as client:
        response=client.get('/api/downloads/android',headers={'Range':'bytes=0-3'})
        assert response.status_code==206 and response.content==b'PK\x03\x04'
        assert 'JAHIZ-Android.apk' in response.headers['content-disposition']
        assert response.headers['content-type']=='application/vnd.android.package-archive'

def test_missing_apk_has_clear_error(tmp_path,monkeypatch):
    monkeypatch.setenv('JAHIZ_APK_PATH',str(tmp_path/'missing.apk'))
    with TestClient(app) as client:
        assert client.get('/api/downloads/android').status_code==404
