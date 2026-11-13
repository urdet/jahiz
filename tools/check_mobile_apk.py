"""Inspect the generated debug APK for its actual endpoint and font asset."""
from pathlib import Path
import hashlib
from zipfile import ZipFile

apk=Path('mobile/build/app/outputs/flutter-apk/app-debug.apk')
with ZipFile(apk) as archive:
    font='assets/flutter_assets/assets/fonts/CairoVariable.ttf'
    assert hashlib.sha256(archive.read(font)).digest()==hashlib.sha256(Path('mobile/assets/fonts/CairoVariable.ttf').read_bytes()).digest()
    needle=b'http://192.168.137.1:8000/api'
    found=False
    with archive.open('assets/flutter_assets/kernel_blob.bin') as source:
        tail=b''
        while chunk:=source.read(1024*1024):
            combined=tail+chunk
            if needle in combined:
                found=True
                break
            tail=combined[-len(needle):]
    assert found,'The expected LAN endpoint is missing from the debug kernel.'
print('APK verified: http://192.168.137.1:8000/api and bundled Cairo font; bytes:',apk.stat().st_size)
