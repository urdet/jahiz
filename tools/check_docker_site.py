"""Check the Docker site's real LAN URL, proxy, authentication and bundled fonts."""
import json
import urllib.request

opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
for host in ['http://127.0.0.1:8080','http://192.168.137.1:8080']:
    with opener.open(host+'/healthz',timeout=10) as response:
        assert response.status==200
    credentials=json.dumps({'email':'encadrant@jahiz.example','password':'Jahiz-Demo-2026!'}).encode()
    request=urllib.request.Request(host+'/api/auth/login',data=credentials,headers={'Content-Type':'application/json'})
    with opener.open(request,timeout=15) as response:
        token=json.load(response)['access_token']
    with opener.open(urllib.request.Request(host+'/api/pilgrims',headers={'Authorization':'Bearer '+token}),timeout=10) as response:
        pilgrims=json.load(response)
        assert len(pilgrims)>0
    for name in ['ManropeVariable.ttf','CairoVariable.ttf']:
        with opener.open(host+'/fonts/'+name,timeout=10) as response:
            assert response.read(4)==b'\x00\x01\x00\x00'
    print(host,'OK: nginx + authenticated API proxy + profiles + fonts',flush=True)
with opener.open('http://192.168.137.1:8000/health',timeout=10) as response:
    assert json.load(response)['status']=='ok'
print('Mobile LAN API 192.168.137.1:8000 OK',flush=True)
