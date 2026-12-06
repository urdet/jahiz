"""Run the real web against disposable data, or serve that isolated stack for inspection.

Usage: .venv\Scripts\python tools/verify_platform.py [--serve-only] [--skip-build]
Never opens or migrates the repository's jahiz.db or any Compose volume.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]

def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]

def wait_for(url, process):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError(f'Server stopped before becoming ready: {url}')
        try:
            with opener.open(url, timeout=1) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(.2)
    raise RuntimeError(f'Server readiness timeout: {url}')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serve-only', action='store_true')
    parser.add_argument('--skip-build', action='store_true')
    args = parser.parse_args()
    node = shutil.which('node')
    if not node:
        raise RuntimeError('Node is required')
    work = ROOT / 'tmp/implementation' / ('checks-' + secrets.token_hex(4))
    work.mkdir(parents=True)
    db = work / 'test.db'
    api_port, web_port = free_port(), free_port()
    while web_port == api_port:
        web_port = free_port()
    env = {**os.environ, 'DATABASE_URL': 'sqlite:///' + db.as_posix(), 'DEMO_MODE': 'true', 'JWT_SECRET': secrets.token_urlsafe(48), 'JAHIZ_PLATFORM_QA_DISPOSABLE': '1', 'JAHIZ_TEST_URL': f'http://127.0.0.1:{web_port}'}
    env['JAHIZ_MEDIA_DIR'] = str(work / 'media')
    apk = ROOT / 'mobile/build/app/outputs/flutter-apk/app-debug.apk'
    env['JAHIZ_APK_PATH'] = str(apk) if apk.exists() else str(work / 'absent.apk')
    def run(command, cwd=ROOT):
        subprocess.run(command, cwd=cwd, env=env, check=True)
    if not args.skip_build:
        run([node, 'node_modules/typescript/bin/tsc', '-b'], ROOT / 'web')
        run([node, 'node_modules/vite/bin/vite.js', 'build'], ROOT / 'web')
    run([sys.executable, '-m', 'alembic', '-c', 'backend/alembic.ini', 'upgrade', 'head'])
    run([sys.executable, '-m', 'backend.seed'])
    preview = ROOT / 'web/test-results/platform-preview.mjs'
    preview.parent.mkdir(exist_ok=True)
    preview.write_text("import {preview} from 'vite';\nconst server=await preview({configFile:false,preview:{host:'127.0.0.1',port:" + str(web_port) + ",strictPort:true,proxy:{'/api':'http://127.0.0.1:" + str(api_port) + "'}}});server.printUrls();\n", encoding='utf-8')
    processes = []
    logs = []
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    def start(command, name, cwd=ROOT):
        log = (work / (name + '.log')).open('wb')
        logs.append(log)
        process = subprocess.Popen(command, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=flags)
        processes.append(process)
        return process
    api_command = [sys.executable, '-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', str(api_port)]
    try:
        api_process = start(api_command, 'api')
        web_process = start([node, str(preview)], 'web', ROOT / 'web')
        wait_for(f'http://127.0.0.1:{api_port}/health', api_process)
        wait_for(env['JAHIZ_TEST_URL'], web_process)
        state = {'web_url': env['JAHIZ_TEST_URL'], 'api_url': f'http://127.0.0.1:{api_port}', 'database': str(db), 'artifacts': str(work)}
        (ROOT / 'tmp/implementation/current-stack.json').write_text(json.dumps(state, indent=2), encoding='utf-8')
        print(json.dumps(state), flush=True)
        if args.serve_only:
            print('Disposable inspection stack ready. Ctrl+C stops only these processes.', flush=True)
            while True:
                time.sleep(1)
        else:
            run([node, 'node_modules/@playwright/test/cli.js', 'test'], ROOT / 'web')
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            login = urllib.request.Request(env['JAHIZ_TEST_URL'] + '/api/auth/login', data=json.dumps({'email': 'admin@jahiz.example', 'password': 'Jahiz-Demo-2026!'}).encode(), headers={'Content-Type':'application/json'})
            token = json.load(opener.open(login))['access_token']
            def content():
                request = urllib.request.Request(env['JAHIZ_TEST_URL'] + '/api/platform/library/exercises', headers={'Authorization':'Bearer ' + token})
                return json.load(opener.open(request))
            before = content()
            asset_urls = {media['url'] for item in before.get('items', []) for media in item.get('definition', {}).get('media', []) if media.get('url', '').startswith('/api/platform/media/')}
            def asset_hashes():
                return {url: hashlib.sha256(opener.open(env['JAHIZ_TEST_URL'] + url).read()).hexdigest() for url in asset_urls}
            media_before = asset_hashes()
            api_process.terminate()
            api_process.wait(timeout=10)
            api_process = start(api_command, 'api-restarted')
            wait_for(f'http://127.0.0.1:{api_port}/health', api_process)
            assert content() == before, 'Persisted library changed across API restart'
            assert asset_hashes() == media_before, 'Uploaded asset bytes changed across API restart'
            print('PASS: persisted library and stable-secret authentication survive API restart.', flush=True)
            if asset_urls:
                print(f'PASS: {len(asset_urls)} uploaded asset(s) survive API restart byte-for-byte.', flush=True)
    finally:
        for process in reversed(processes):
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
        for log in logs:
            log.close()

if __name__ == '__main__':
    main()
