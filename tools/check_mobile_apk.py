"""Inspect the generated debug APK for its actual endpoint and font asset."""
from pathlib import Path
import hashlib
import argparse
from zipfile import ZipFile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--api-url', default='http://192.168.137.1:8000/api')
args = parser.parse_args()
apk=Path('mobile/build/app/outputs/flutter-apk/app-debug.apk')
with ZipFile(apk) as archive:
    for asset in ('fonts/CairoVariable.ttf', 'fonts/Tajawal-Bold.ttf',
                  'fonts/Tajawal-ExtraBold.ttf', 'brand/jahiz-white.png',
                  'brand/jahiz-green.png', 'images/exercise-reference.webp'):
        packaged = archive.read('assets/flutter_assets/assets/' + asset)
        original = Path('mobile/assets', asset).read_bytes()
        assert hashlib.sha256(packaged).digest() == hashlib.sha256(original).digest(), asset
    assert 'assets/flutter_assets/assets/images/haram.webp' not in archive.namelist()
    needle=args.api_url.encode()
    found=False
    with archive.open('assets/flutter_assets/kernel_blob.bin') as source:
        tail=b''
        while chunk:=source.read(1024*1024):
            combined=tail+chunk
            if needle in combined:
                found=True
                break
            tail=combined[-len(needle):]
    assert found,'The expected API endpoint is missing from the debug kernel.'
print('APK verified:', args.api_url, 'and reference fonts, logos and illustration; bytes:',apk.stat().st_size)
