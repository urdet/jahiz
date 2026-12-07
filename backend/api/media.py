"""Admin multipart ingress; only validated exercise assets have public random URLs."""
import os
from pathlib import Path
import re
import tempfile
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from python_multipart import MultipartParser
from python_multipart.exceptions import MultipartParseError
from python_multipart.multipart import parse_options_header
from starlette.concurrency import run_in_threadpool
from backend.core.security import can_create_exercises, staff
from backend.services.media import ALLOWED, MAX_BODY, media_root, validate_content

router = APIRouter(prefix='/platform/media', tags=['Exercise media'])
NAME = re.compile(r'^[0-9a-f]{32}\.(jpg|png|webp|gif|mp4|webm)$')


@router.post('/upload', openapi_extra={'requestBody': {'required': True, 'content': {
    'multipart/form-data': {'schema': {'type': 'object', 'required': ['file'],
        'properties': {'file': {'type': 'string', 'format': 'binary'}}}}}}})
async def upload(request: Request, user=Depends(staff)):
    if not can_create_exercises(user):
        raise HTTPException(403, 'Exercise upload requires a delegated supervisor or administrator')
    content_type, options = parse_options_header(request.headers.get('content-type', ''))
    boundary = options.get(b'boundary')
    if content_type != b'multipart/form-data' or not boundary or len(boundary) > 200:
        raise HTTPException(400, 'Use multipart/form-data with one file field named file')
    length = request.headers.get('content-length')
    if length:
        try:
            if int(length) < 0: raise ValueError()
            if int(length) > MAX_BODY:
                raise HTTPException(413, 'Upload exceeds the 100 MiB maximum request size')
        except ValueError:
            raise HTTPException(400, 'Invalid Content-Length')
    root = media_root()
    temporary = None
    published = None
    handle = None
    state = {'parts': 0, 'headers': {}, 'field': bytearray(), 'value': bytearray(),
             'header_bytes': 0, 'size': 0, 'mime': None, 'finished': False, 'part_finished': False}

    def part_begin():
        state['parts'] += 1
        if state['parts'] != 1:
            raise HTTPException(400, 'Upload exactly one file; additional fields are not accepted')

    def header_field(data, start, end):
        state['header_bytes'] += end - start
        if state['header_bytes'] > 16384:
            raise HTTPException(400, 'Multipart headers are too large')
        state['field'].extend(data[start:end])

    def header_value(data, start, end):
        state['header_bytes'] += end - start
        if state['header_bytes'] > 16384:
            raise HTTPException(400, 'Multipart headers are too large')
        state['value'].extend(data[start:end])

    def header_end():
        key = bytes(state['field']).lower()
        if key in state['headers']:
            raise HTTPException(400, 'Duplicate multipart header')
        state['headers'][key] = bytes(state['value'])
        state['field'].clear(); state['value'].clear()

    def headers_finished():
        disposition, parameters = parse_options_header(state['headers'].get(b'content-disposition', b''))
        if disposition != b'form-data' or parameters.get(b'name') != b'file' or not parameters.get(b'filename'):
            raise HTTPException(400, 'A file field named file is required')
        try:
            mime = state['headers'].get(b'content-type', b'').decode('ascii').lower().strip()
        except UnicodeDecodeError:
            raise HTTPException(415, 'Unsupported media MIME type')
        if mime not in ALLOWED:
            raise HTTPException(415, 'Supported types: JPEG, PNG, WebP, GIF, MP4 and WebM')
        state['mime'] = mime

    def part_data(data, start, end):
        if not state['mime']:
            raise HTTPException(400, 'Missing file headers')
        state['size'] += end - start
        limit = ALLOWED[state['mime']][2]
        if state['size'] > limit:
            raise HTTPException(413, f'File exceeds its {limit // (1024 * 1024)} MiB limit')
        handle.write(data[start:end])

    def part_end():
        state['part_finished'] = True

    def body_end():
        state['finished'] = True

    try:
        root.mkdir(parents=True, exist_ok=True)
        handle = tempfile.NamedTemporaryFile(mode='w+b', dir=root, prefix='.incoming-', delete=False)
        temporary = Path(handle.name)
        parser = MultipartParser(boundary, {
            'on_part_begin': part_begin, 'on_header_field': header_field,
            'on_header_value': header_value, 'on_header_end': header_end,
            'on_headers_finished': headers_finished, 'on_part_data': part_data,
            'on_part_end': part_end, 'on_end': body_end},
            max_header_count=8, max_header_size=16384)
        received = 0
        async for chunk in request.stream():
            received += len(chunk)
            if received > MAX_BODY:
                raise HTTPException(413, 'Upload exceeds the 100 MiB maximum request size')
            parser.write(chunk)
        parser.finalize()
        if not state['finished'] or not state['part_finished'] or state['parts'] != 1:
            raise HTTPException(400, 'Malformed or truncated multipart upload')
        if state['size'] == 0:
            raise HTTPException(422, 'The uploaded file is empty')
        handle.close(); handle = None
        await run_in_threadpool(validate_content, temporary, state['mime'])
        extension, kind, _, _ = ALLOWED[state['mime']]
        for _ in range(5):
            name = f'{uuid4().hex}.{extension}'
            target = root / name
            try:
                # Hard-link publication is atomic and cannot replace an existing asset.
                os.link(temporary, target)
                published = target
                break
            except FileExistsError:
                continue
        if published is None:
            raise HTTPException(503, 'Could not allocate an immutable media filename')
        return {'url': f'/api/platform/media/{name}', 'name': name,
                'mime_type': state['mime'], 'size': state['size'], 'type': kind}
    except MultipartParseError:
        raise HTTPException(400, 'Malformed multipart upload')
    except OSError:
        raise HTTPException(503, 'Media storage is unavailable; try again later')
    finally:
        if handle is not None:
            handle.close()
        if temporary is not None:
            temporary.unlink(missing_ok=True)


@router.get('/{name}')
@router.head('/{name}')
def media_file(name: str):
    if not NAME.fullmatch(name):
        raise HTTPException(404, 'Media asset not found')
    root = media_root()
    candidate = root / name
    if candidate.is_symlink() or candidate.resolve().parent != root or not candidate.is_file():
        raise HTTPException(404, 'Media asset not found')
    extension = name.rsplit('.', 1)[1]
    mime = next(m for m, definition in ALLOWED.items() if definition[0] == extension)
    return FileResponse(candidate, media_type=mime, filename=name, content_disposition_type='inline',
        headers={'Cache-Control': 'public, max-age=31536000, immutable',
                 'X-Content-Type-Options': 'nosniff',
                 'Content-Security-Policy': "default-src 'none'; sandbox"})
