"""Lossless web-font encoding. Requires fonttools and brotli in the local venv."""
from pathlib import Path
from fontTools.ttLib import TTFont

fonts=Path(__file__).resolve().parents[1]/'web/public/fonts'
for name in ('CairoVariable','ManropeVariable','Tajawal-Bold','Tajawal-ExtraBold'):
    font=TTFont(fonts/f'{name}.ttf')
    font.flavor='woff2'
    font.save(fonts/f'{name}.woff2')
    print(name,(fonts/f'{name}.woff2').stat().st_size)
