import io
import re
import struct
from fastapi.testclient import TestClient
from PIL import Image
import pytest
from backend.main import app
from backend.tests.test_workflow import env, auth
from backend.services import media


def image_bytes(format='PNG'):
    output = io.BytesIO()
    Image.new('RGB', (8, 8), '#126343').save(output, format=format)
    return output.getvalue()


def box(kind, data):
    return struct.pack('>I4s', len(data) + 8, kind) + data


def mp4_bytes():
    # Container with a visual sample entry, video handler and nonempty data box.
    sample = bytearray(78)
    sample[24:28] = struct.pack('>HH', 16, 16)
    stsd = box(b'stsd', b'\0\0\0\0' + struct.pack('>I', 1) + box(b'avc1', sample))
    mdia = box(b'mdia', box(b'hdlr', b'\0' * 8 + b'vide' + b'\0' * 12) + box(b'minf', box(b'stbl', stsd)))
    return box(b'ftyp', b'isom\0\0\0\0isommp42') + box(b'moov', box(b'trak', mdia)) + box(b'mdat', b'\0\0\0\1\x65\x88\x84')


def ebml(kind, data):
    key = kind.to_bytes((kind.bit_length() + 7) // 8, 'big')
    for length in range(1, 9):
        if len(data) < (1 << (length * 7)) - 1:
            return key + ((1 << (length * 7)) | len(data)).to_bytes(length, 'big') + data


def webm_bytes():
    video = ebml(0xE0, ebml(0xB0, b'\x10') + ebml(0xBA, b'\x10'))
    track = ebml(0xAE, ebml(0x83, b'\x01') + ebml(0x86, b'V_VP8') + video)
    return ebml(0x1A45DFA3, ebml(0x4282, b'webm')) + ebml(0x18538067,
        ebml(0x1654AE6B, track) + ebml(0x1F43B675, ebml(0xA3, b'\x81\0\0\x80frame')))


@pytest.fixture
def storage(tmp_path, monkeypatch):
    root = tmp_path / 'assets'
    monkeypatch.setenv('JAHIZ_MEDIA_DIR', str(root))
    return root


def upload(c, name, data, mime, uid=1):
    return c.post('/api/platform/media/upload', headers=auth(uid), files={'file': (name, data, mime)})


def test_admin_upload_public_range_and_storage_reuse(env, storage):
    c, _ = env
    body = image_bytes()
    response = upload(c, '../../private/document.svg', body, 'image/png')
    assert response.status_code == 200, response.text
    result = response.json()
    assert re.fullmatch(r'[0-9a-f]{32}\.png', result['name'])
    assert result == {'url': '/api/platform/media/' + result['name'], 'name': result['name'],
        'mime_type': 'image/png', 'type': 'image', 'size': len(body)}
    assert [p.name for p in storage.iterdir()] == [result['name']]
    public = c.get(result['url'])
    assert public.status_code == 200 and public.content == body
    assert public.headers['x-content-type-options'] == 'nosniff'
    assert 'immutable' in public.headers['cache-control']
    with TestClient(app) as restarted:
        assert restarted.get(result['url']).content == body
    second = upload(c, 'same.png', body, 'image/png').json()
    assert second['url'] != result['url']
    assert c.get(result['url']).content == body
    video = upload(c, 'exercise.mp4', mp4_bytes(), 'video/mp4')
    assert video.status_code == 200, video.text
    partial = c.get(video.json()['url'], headers={'Range': 'bytes=0-15'})
    assert partial.status_code == 206 and partial.content == mp4_bytes()[:16]
    assert partial.headers['content-range'] == f'bytes 0-15/{len(mp4_bytes())}'
    assert c.head(video.json()['url']).headers['content-type'] == 'video/mp4'


@pytest.mark.parametrize('format,mime,type', [('JPEG','image/jpeg','image'), ('WEBP','image/webp','image'), ('GIF','image/gif','gif')])
def test_raster_formats_and_youtube_definition_compatibility(env, storage, format, mime, type):
    c, _ = env
    response = upload(c, 'asset', image_bytes(format), mime)
    assert response.status_code == 200, response.text
    assert response.json()['type'] == type
    definition = {'name': 'عرض تمرين', 'definition': {'media': [
        {'type': type, 'url': response.json()['url']},
        {'type': 'video', 'url': 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'}]}}
    saved = c.post('/api/platform/library/exercises', headers=auth(1), json=definition)
    assert saved.status_code == 200, saved.text
    assert saved.json()['definition']['media'][1]['url'] == definition['definition']['media'][1]['url']


def test_webm_and_container_validation(env, storage):
    c, _ = env
    good = upload(c, 'clip.webm', webm_bytes(), 'video/webm')
    assert good.status_code == 200, good.text
    assert c.get(good.json()['url']).headers['content-type'] == 'video/webm'
    cases = [
        ('video/mp4', b'<html><script>alert(1)</script></html>'),
        ('video/mp4', mp4_bytes()[:-2]),
        ('video/mp4', box(b'ftyp', b'isom\0\0\0\0isom') + box(b'mdat', b'not a video track')),
        ('video/webm', webm_bytes().replace(b'webm', b'html')),
        ('video/webm', webm_bytes()[:-1]),
    ]
    for mime, content in cases:
        response = upload(c, 'clip', content, mime)
        assert response.status_code == 422, response.text
    assert len(list(storage.iterdir())) == 1


def test_upload_permission_mime_content_and_traversal_rejection(env, storage):
    c, _ = env
    for headers in ({}, auth(2), auth(1, 'pilgrim')):
        response = c.post('/api/platform/media/upload', headers=headers,
            files={'file': ('test.png', image_bytes(), 'image/png')})
        assert response.status_code in (401, 403)
    assert not storage.exists()
    assert upload(c, 'test.svg', b'<svg xmlns="http://www.w3.org/2000/svg"/>', 'image/svg+xml').status_code == 415
    for body, mime in [(b'<html>unsafe</html>', 'image/png'), (image_bytes('JPEG'), 'image/png'),
                       (image_bytes()[:24], 'image/png'), (b'', 'image/png')]:
        assert upload(c, 'test.png', body, mime).status_code == 422
    assert list(storage.iterdir()) == []
    for path in ('/api/platform/media/not-a-random-name.png', '/api/platform/media/%2e%2e%2fsecret',
                 '/api/platform/media/' + 'a' * 32 + '.html'):
        assert c.get(path).status_code == 404


def test_upload_size_limits_multipart_errors_and_partial_cleanup(env, storage, monkeypatch):
    c, _ = env
    original = media.ALLOWED['image/png']
    monkeypatch.setitem(media.ALLOWED, 'image/png', (original[0], original[1], 32, original[3]))
    assert upload(c, 'too-big.png', image_bytes(), 'image/png').status_code == 413
    assert list(storage.iterdir()) == []
    wrong = c.post('/api/platform/media/upload', headers=auth(1), files={'other': ('x.png', image_bytes(), 'image/png')})
    assert wrong.status_code == 400
    multiple = c.post('/api/platform/media/upload', headers=auth(1), files=[
        ('file', ('a.png', b'x', 'image/png')), ('file', ('b.png', b'y', 'image/png'))])
    assert multiple.status_code == 400
    truncated = c.post('/api/platform/media/upload', headers={**auth(1), 'Content-Type': 'multipart/form-data; boundary=test'},
        content=b'--test\r\nContent-Disposition: form-data; name="file"; filename="a.png"\r\nContent-Type: image/png\r\n\r\nx')
    assert truncated.status_code == 400
    assert c.post('/api/platform/media/upload', headers={**auth(1), 'Content-Length': str(media.MAX_BODY + 1),
        'Content-Type': 'multipart/form-data; boundary=test'}, content=b'').status_code == 413
    assert list(storage.iterdir()) == []


def test_storage_failures_are_retryable(env, tmp_path, monkeypatch):
    c, _ = env
    file = tmp_path / 'not-a-directory'
    file.write_text('occupied')
    monkeypatch.setenv('JAHIZ_MEDIA_DIR', str(file))
    assert upload(c, 'a.png', image_bytes(), 'image/png').status_code == 503
