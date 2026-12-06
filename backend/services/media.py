"""Public exercise assets only: bounded local storage and format validation."""
import os
from pathlib import Path
import struct
import warnings
from fastapi import HTTPException
from PIL import Image, UnidentifiedImageError

MIB = 1024 * 1024
ALLOWED = {
    'image/jpeg': ('jpg', 'image', 10 * MIB, 'JPEG'),
    'image/png': ('png', 'image', 10 * MIB, 'PNG'),
    'image/webp': ('webp', 'image', 10 * MIB, 'WEBP'),
    'image/gif': ('gif', 'gif', 20 * MIB, 'GIF'),
    'video/mp4': ('mp4', 'video', 100 * MIB, None),
    'video/webm': ('webm', 'video', 100 * MIB, None),
}
MAX_BODY = 100 * MIB + 64 * 1024
MAX_IMAGE_PIXELS = 24_000_000
MAX_ANIMATION_PIXELS = 80_000_000
MAX_ANIMATION_FRAMES = 500


def media_root():
    return Path(os.getenv('JAHIZ_MEDIA_DIR', str(Path(__file__).resolve().parents[2] / 'var' / 'media'))).resolve()


def invalid(message='File content does not match a valid supported media format'):
    raise HTTPException(422, message)


def validate_image(path, expected):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(path) as image:
                if image.format != expected:
                    invalid('Declared MIME type does not match image content')
                if image.width * image.height > MAX_IMAGE_PIXELS:
                    invalid('Image dimensions exceed the 24 megapixel limit')
                image.verify()
            with Image.open(path) as image:
                frames, total = 0, 0
                while True:
                    frames += 1
                    total += image.width * image.height
                    if frames > MAX_ANIMATION_FRAMES or total > MAX_ANIMATION_PIXELS:
                        invalid('Animation exceeds 500 frames or 80 million decoded pixels')
                    image.load()
                    try:
                        image.seek(frames)
                    except EOFError:
                        break
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError,
            Image.DecompressionBombError, Image.DecompressionBombWarning):
        invalid('Image is corrupt or exceeds safe decoding limits')


def mp4_boxes(stream, start, end):
    position = start
    for _ in range(10000):
        if position == end:
            return
        if end - position < 8:
            invalid('Truncated MP4 container')
        stream.seek(position)
        size, kind = struct.unpack('>I4s', stream.read(8))
        header = 8
        if size == 1:
            if end - position < 16:
                invalid('Truncated MP4 container')
            size = struct.unpack('>Q', stream.read(8))[0]
            header = 16
        elif size == 0:
            size = end - position
        if size < header or position + size > end:
            invalid('Invalid MP4 box length')
        yield kind, position + header, position + size
        position += size
    invalid('MP4 container has too many boxes')


def mp4_video_track(stream, start, end):
    for kind, begin, finish in mp4_boxes(stream, start, end):
        if kind != b'mdia':
            continue
        video, sample_table = False, None
        for child, a, b in mp4_boxes(stream, begin, finish):
            if child == b'hdlr' and b - a >= 12:
                stream.seek(a + 8)
                video = stream.read(4) == b'vide'
            elif child == b'minf':
                sample_table = (a, b)
        if not video or not sample_table:
            continue
        for child, a, b in mp4_boxes(stream, *sample_table):
            if child != b'stbl':
                continue
            for atom, c, d in mp4_boxes(stream, a, b):
                if atom != b'stsd' or d - c < 8:
                    continue
                stream.seek(c + 4)
                count = struct.unpack('>I', stream.read(4))[0]
                entries = list(mp4_boxes(stream, c + 8, d))
                if not count or count != len(entries):
                    invalid('MP4 sample description is invalid')
                for codec, e, f in entries:
                    if codec not in (b'avc1', b'avc3', b'hvc1', b'hev1', b'av01', b'vp09', b'mp4v'):
                        continue
                    if f - e < 78:
                        invalid('MP4 video sample description is truncated')
                    stream.seek(e + 24)
                    width, height = struct.unpack('>HH', stream.read(4))
                    if not width or not height or width > 16384 or height > 16384:
                        invalid('MP4 video dimensions are invalid')
                    return True
    return False


def validate_mp4(path):
    with path.open('rb') as stream:
        boxes = list(mp4_boxes(stream, 0, path.stat().st_size))
        if not boxes or boxes[0][0] != b'ftyp':
            invalid('An MP4 file must contain a valid file-type box')
        _, start, end = boxes[0]
        if end - start < 8 or end - start > 4096 or (end - start) % 4:
            invalid('MP4 file-type box is invalid')
        stream.seek(start)
        brands = stream.read(end - start)
        known = {b'isom', b'iso2', b'iso3', b'iso4', b'iso5', b'iso6', b'mp41', b'mp42', b'avc1', b'dash', b'M4V ', b'MSNV'}
        if not ({brands[:4]} | {brands[n:n + 4] for n in range(8, len(brands), 4)}) & known:
            invalid('Unsupported MP4 brand; export as MP4 or WebM')
        data = any(kind == b'mdat' and end > start for kind, start, end in boxes)
        track = False
        for kind, start, end in boxes:
            if kind == b'moov':
                for child, a, b in mp4_boxes(stream, start, end):
                    if child == b'trak' and mp4_video_track(stream, a, b):
                        track = True
        if not data or not track:
            invalid('MP4 must contain video sample data and a supported video track')


def ebml_vint(stream, *, identifier=False):
    byte = stream.read(1)
    if not byte or byte[0] == 0:
        invalid('Invalid WebM element')
    first = byte[0]
    length = 1
    mask = 128
    while not first & mask:
        length += 1
        mask >>= 1
    if length > (4 if identifier else 8):
        invalid('Invalid WebM element length')
    rest = stream.read(length - 1)
    if len(rest) != length - 1:
        invalid('Truncated WebM element')
    value = int.from_bytes(bytes([first if identifier else first & (mask - 1)]) + rest, 'big')
    unknown = not identifier and value == (1 << (7 * length)) - 1
    return value, unknown


def ebml_elements(stream, start, end):
    position = start
    for _ in range(100000):
        if position == end:
            return
        stream.seek(position)
        kind, _ = ebml_vint(stream, identifier=True)
        size, unknown = ebml_vint(stream)
        begin = stream.tell()
        if unknown and kind not in (0x18538067, 0x1F43B675):
            invalid('Unsupported unknown-length WebM element')
        finish = end if unknown else begin + size
        if finish > end or begin > end:
            invalid('Truncated WebM container')
        yield kind, begin, finish
        position = finish
    invalid('WebM container has too many elements')


def webm_video_track(stream, start, end):
    video, codec, width, height = False, False, 0, 0
    for kind, a, b in ebml_elements(stream, start, end):
        if kind in (0x83, 0x86):
            if b - a > 64:
                invalid('WebM track metadata is invalid')
            stream.seek(a)
            value = stream.read(b - a)
            if kind == 0x83: video = int.from_bytes(value, 'big') == 1
            else: codec = value in (b'V_VP8', b'V_VP9', b'V_AV1')
        elif kind == 0xE0:
            for field, c, d in ebml_elements(stream, a, b):
                if field in (0xB0, 0xBA):
                    if not 1 <= d - c <= 4:
                        invalid('WebM video dimensions are invalid')
                    stream.seek(c)
                    value = int.from_bytes(stream.read(d - c), 'big')
                    if field == 0xB0: width = value
                    else: height = value
    return video and codec and 0 < width <= 16384 and 0 < height <= 16384


def validate_webm(path):
    with path.open('rb') as stream:
        roots = list(ebml_elements(stream, 0, path.stat().st_size))
        if not roots or roots[0][0] != 0x1A45DFA3:
            invalid('WebM must start with an EBML header')
        doctype, video, frames = False, False, False
        for kind, start, end in roots:
            if kind == 0x1A45DFA3:
                for field, a, b in ebml_elements(stream, start, end):
                    if field == 0x4282 and b - a == 4:
                        stream.seek(a)
                        doctype = stream.read(4) == b'webm'
            elif kind == 0x18538067:
                for child, a, b in ebml_elements(stream, start, end):
                    if child == 0x1654AE6B:
                        for entry, c, d in ebml_elements(stream, a, b):
                            if entry == 0xAE and webm_video_track(stream, c, d): video = True
                    elif child == 0x1F43B675:
                        for block, c, d in ebml_elements(stream, a, b):
                            if block == 0xA3 and d - c > 4: frames = True
                            elif block == 0xA0:
                                frames |= any(tag == 0xA1 and f - e > 4 for tag, e, f in ebml_elements(stream, c, d))
        if not doctype or not video or not frames:
            invalid('WebM must contain its document type, supported video track and frame blocks')


def validate_content(path, mime):
    expected = ALLOWED[mime][3]
    if expected:
        validate_image(path, expected)
    elif mime == 'video/mp4':
        validate_mp4(path)
    else:
        validate_webm(path)
