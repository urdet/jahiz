"""Fetch OFL licensed fonts from Google Fonts' official GitHub repository."""
import base64
import hashlib
import json
import shutil
import urllib.request
from pathlib import Path

target=Path('web/public/fonts')
target.mkdir(parents=True,exist_ok=True)
mobile=Path('mobile/assets/fonts')
mobile.mkdir(parents=True,exist_ok=True)
items=[('ManropeVariable.ttf','manrope/Manrope%5Bwght%5D.ttf'),('Manrope-OFL.txt','manrope/OFL.txt'),('CairoVariable.ttf','cairo/Cairo%5Bslnt%2Cwght%5D.ttf'),('Cairo-OFL.txt','cairo/OFL.txt')]
for name,source in items:
    request=urllib.request.Request('https://api.github.com/repos/google/fonts/contents/ofl/'+source,headers={'User-Agent':'JAHIZ-font-setup'})
    with urllib.request.urlopen(request,timeout=25) as response:
        asset=json.load(response)
    if asset.get('encoding')=='base64' and asset.get('content'):
        data=base64.b64decode(asset['content'])
    else:
        with urllib.request.urlopen(asset['git_url'],timeout=25) as response:
            data=base64.b64decode(json.load(response)['content'])
    (target/name).write_bytes(data)
    print(name,len(data),hashlib.sha256(data).hexdigest(),flush=True)
for name in ['CairoVariable.ttf','Cairo-OFL.txt']:
    shutil.copy2(target/name,mobile/name)
